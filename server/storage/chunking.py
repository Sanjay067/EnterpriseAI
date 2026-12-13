"""Token-aware semantic chunking and vector indexing service for GovRAG."""

import re
import uuid
from typing import Any
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from server.db.models.document import Chunk
from server.llm import get_embedding_service


class ChunkingService:
    """Provides semantic boundary text splitting and vector embedding for documents."""

    @staticmethod
    def chunk_text(
        text: str,
        target_chunk_chars: int = 1000,
        overlap_chars: int = 150,
    ) -> list[str]:
        """Split text into semantically cohesive chunks respecting paragraphs and sentences.
        
        Algorithm:
        1. Split into primary paragraphs (\n\n+).
        2. Group short consecutive paragraphs up to target_chunk_chars.
        3. If a single paragraph exceeds target_chunk_chars, split on sentence boundaries (.!?\n).
        4. Apply overlap_chars sliding window when crossing split boundaries.
        """
        raw_text = text.strip()
        if not raw_text:
            return []

        if len(raw_text) <= target_chunk_chars:
            return [raw_text]

        # 1. Normalize line breaks and split into paragraphs
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", raw_text) if p.strip()]
        if not paragraphs:
            paragraphs = [raw_text]

        chunks: list[str] = []
        current_chunk: list[str] = []
        current_len = 0

        for para in paragraphs:
            para_len = len(para)

            # If a single paragraph is larger than target_chunk_chars, break it by sentences
            if para_len > target_chunk_chars:
                # Flush existing buffer first
                if current_chunk:
                    chunk_str = "\n\n".join(current_chunk).strip()
                    if chunk_str:
                        chunks.append(chunk_str)
                    current_chunk = []
                    current_len = 0

                sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", para) if s.strip()]
                if not sentences:
                    sentences = [para]

                sent_buf: list[str] = []
                sent_len = 0
                for sent in sentences:
                    if sent_len + len(sent) > target_chunk_chars and sent_buf:
                        chunks.append(" ".join(sent_buf))
                        # Retain overlap from end of sent_buf if available
                        overlap_buf: list[str] = []
                        o_len = 0
                        for prev_s in reversed(sent_buf):
                            if o_len + len(prev_s) <= overlap_chars:
                                overlap_buf.insert(0, prev_s)
                                o_len += len(prev_s)
                            else:
                                break
                        sent_buf = overlap_buf + [sent]
                        sent_len = sum(len(s) for s in sent_buf) + len(sent_buf)
                    else:
                        sent_buf.append(sent)
                        sent_len += len(sent) + 1

                if sent_buf:
                    chunks.append(" ".join(sent_buf))
            else:
                # Paragraph fits or can be accumulated
                if current_len + para_len > target_chunk_chars and current_chunk:
                    chunk_str = "\n\n".join(current_chunk).strip()
                    if chunk_str:
                        chunks.append(chunk_str)
                    
                    # Compute overlap from previous paragraph if feasible
                    if overlap_chars > 0 and len(current_chunk[-1]) <= overlap_chars:
                        current_chunk = [current_chunk[-1], para]
                        current_len = len(current_chunk[0]) + para_len + 2
                    else:
                        current_chunk = [para]
                        current_len = para_len
                else:
                    current_chunk.append(para)
                    current_len += para_len + 2

        if current_chunk:
            chunk_str = "\n\n".join(current_chunk).strip()
            if chunk_str:
                chunks.append(chunk_str)

        return chunks if chunks else [raw_text]

    @classmethod
    async def index_document_version(
        cls,
        session: AsyncSession,
        version_id: UUID,
        block_id: UUID,
        sub_kb_id: UUID,
        kb_id: UUID,
        content: str,
        target_chunk_chars: int = 1000,
        overlap_chars: int = 150,
    ) -> int:
        """Chunk document content, compute embeddings via EmbeddingService, and insert into chunks table."""
        text_chunks = cls.chunk_text(
            text=content,
            target_chunk_chars=target_chunk_chars,
            overlap_chars=overlap_chars,
        )
        if not text_chunks:
            return 0

        embedding_svc = get_embedding_service()

        for idx, chunk_str in enumerate(text_chunks, start=1):
            if hasattr(embedding_svc, "embed_text"):
                vec = await embedding_svc.embed_text(chunk_str)
            else:
                vec = await embedding_svc.embed(chunk_str)

            has_valid_vector = any(v != 0.0 for v in vec) if vec else False

            chunk_obj = Chunk(
                chunk_id=uuid.uuid4(),
                version_id=version_id,
                block_id=block_id,
                sub_kb_id=sub_kb_id,
                kb_id=kb_id,
                chunk_no=idx,
                text=chunk_str,
                embedding=vec if has_valid_vector else None,
            )
            session.add(chunk_obj)

        return len(text_chunks)
