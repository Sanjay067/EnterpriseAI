"""Document storage adapter for unstructured content (PDF, DOCX, TXT, Markdown)."""

import hashlib
import io
from typing import Any
from uuid import UUID, uuid4
try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

try:
    import pypdf
except ImportError:
    pypdf = None

try:
    import docx
except ImportError:
    docx = None

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from server.audit.service import AuditService
from server.db.models.document import Block, Version
from server.db.models.enums import LifecycleStatus, SubKBType, VersionStatus
from server.db.models.kb import KnowledgeBase, SubKB
from server.storage.base import IngestionResult, StorageAdapter
from server.storage.chunking import ChunkingService


class DocumentStorageAdapter(StorageAdapter):
    """Adapter for unstructured documents (PDF, DOCX, TXT) into pgvector chunks and versioned blocks."""

    @staticmethod
    def extract_text(file_bytes: bytes, filename: str) -> str:
        """Extract clean plain text from PDF, DOCX, or text/markdown files."""
        lower_name = filename.lower()
        if lower_name.endswith(".pdf"):
            if fitz is not None:
                doc = fitz.open(stream=file_bytes, filetype="pdf")
                pages = [page.get_text() for page in doc]
                return "\n\n".join(p.strip() for p in pages if p.strip())
            elif pypdf is not None:
                reader = pypdf.PdfReader(io.BytesIO(file_bytes))
                pages = [page.extract_text() or "" for page in reader.pages]
                return "\n\n".join(p.strip() for p in pages if p.strip())
            return file_bytes.decode("utf-8", errors="replace")
        elif lower_name.endswith(".docx"):
            if docx is not None:
                doc = docx.Document(io.BytesIO(file_bytes))
                paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
                return "\n\n".join(paragraphs)
            return file_bytes.decode("utf-8", errors="replace")
        else:
            # Assume plain text / markdown / utf-8
            return file_bytes.decode("utf-8", errors="replace")

    async def ingest(
        self,
        session: AsyncSession,
        kb_id: UUID,
        org_id: UUID,
        actor_id: UUID,
        payload: Any,
        **kwargs: Any,
    ) -> IngestionResult:
        """Ingest unstructured document into the vector-indexed document sub-store.

        payload can be either:
          - dict with keys: 'title', 'content', 'type', 'direct_push', 'base_block_id'
          - or raw file bytes with kwargs: 'filename', 'title', 'block_type', 'direct_push', 'base_block_id'
        """
        filename = kwargs.get("filename", "document.txt")
        title = kwargs.get("title") or (payload.get("title") if isinstance(payload, dict) else filename)
        block_type = kwargs.get("block_type") or (payload.get("type") if isinstance(payload, dict) else "policy")
        is_direct = kwargs.get("direct_push", False)
        if isinstance(payload, dict) and "direct_push" in payload:
            is_direct = payload["direct_push"]

        base_block_id_raw = kwargs.get("base_block_id") or (payload.get("base_block_id") if isinstance(payload, dict) else None)
        base_block_id = None
        if base_block_id_raw:
            try:
                base_block_id = UUID(str(base_block_id_raw))
            except Exception:
                base_block_id = None

        if isinstance(payload, bytes):
            content = self.extract_text(payload, filename)
        elif isinstance(payload, dict):
            content = payload.get("content", "")
        else:
            content = str(payload)

        content = content.strip()
        if not content:
            raise ValueError("Document content cannot be empty.")

        # Find document sub_kb for this KB
        sub_kb = (
            await session.execute(
                select(SubKB).where(SubKB.kb_id == kb_id, SubKB.type == SubKBType.DOCUMENT)
            )
        ).scalar_one_or_none()

        if not sub_kb:
            raise ValueError(f"Document sub-store not provisioned for KB {kb_id}")

        if base_block_id:
            existing_block = (
                await session.execute(
                    select(Block).where(Block.block_id == base_block_id, Block.kb_id == kb_id)
                )
            ).scalar_one_or_none()
            if not existing_block:
                raise ValueError(f"Target document block {base_block_id} not found in KB {kb_id}")

            block = existing_block
            block_id = block.block_id
            block_type = block.type

            highest_v = (
                await session.execute(
                    select(Version)
                    .where(Version.block_id == block_id)
                    .order_by(Version.version_no.desc())
                )
            ).scalars().first()
            version_no = (highest_v.version_no + 1) if highest_v else 1
            base_version_id = block.current_version_id or (highest_v.version_id if highest_v else None)
        else:
            block_id = uuid4()
            block = Block(
                block_id=block_id,
                sub_kb_id=sub_kb.sub_kb_id,
                kb_id=kb_id,
                type=block_type,
                status=LifecycleStatus.ACTIVE,
                current_version_id=None,
            )
            session.add(block)
            version_no = 1
            base_version_id = None

        version_id = uuid4()
        c_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()

        new_version = Version(
            version_id=version_id,
            block_id=block_id,
            version_no=version_no,
            base_version_id=base_version_id,
            title=title,
            content=content,
            content_hash=c_hash,
            author_id=actor_id,
            status=VersionStatus.APPROVED if is_direct else VersionStatus.PENDING,
            direct_push=is_direct,
        )
        session.add(new_version)

        chunks_created = 0
        if is_direct:
            block.current_version_id = version_id
            chunks_created = await ChunkingService.index_document_version(
                session=session,
                version_id=version_id,
                block_id=block_id,
                sub_kb_id=sub_kb.sub_kb_id,
                kb_id=kb_id,
                content=content,
            )

            await AuditService.log_lifecycle_event(
                session=session,
                actor_id=actor_id,
                org_id=org_id,
                action="version.direct_commit",
                target_type="version",
                target_id=str(version_id),
                details={
                    "title": title,
                    "content_hash": c_hash,
                    "kb_id": str(kb_id),
                    "version_no": version_no,
                    "base_version_id": str(base_version_id) if base_version_id else None,
                    "chunks": chunks_created,
                },
            )
        else:
            # Strict Draft Quarantine: Document is saved as PENDING and completely blind to vector search
            await AuditService.log_lifecycle_event(
                session=session,
                actor_id=actor_id,
                org_id=org_id,
                action="approval.submission",
                target_type="version",
                target_id=str(version_id),
                details={
                    "title": title,
                    "content_hash": c_hash,
                    "kb_id": str(kb_id),
                    "version_no": version_no,
                    "base_version_id": str(base_version_id) if base_version_id else None,
                    "quarantine": True,
                },
            )

        return IngestionResult(
            success=True,
            data_plane="document",
            kb_id=kb_id,
            item_id=str(version_id),
            count=1,
            status="approved" if is_direct else "pending_approval",
            details={
                "block_id": str(block_id),
                "version_id": str(version_id),
                "version_no": version_no,
                "base_version_id": str(base_version_id) if base_version_id else None,
                "content_hash": c_hash,
                "is_direct": is_direct,
                "chunks_indexed": chunks_created,
                "title": title,
            },
            message=f"Document '{title}' (v{version_no}) successfully ingested ({'indexed' if is_direct else 'quarantined for approval'}).",
        )

