"""Unit tests for ChunkingService semantic splitting and overlap."""

import pytest
from server.storage.chunking import ChunkingService


def test_chunking_short_text():
    text = "Short policy document under limit."
    chunks = ChunkingService.chunk_text(text, target_chunk_chars=500)
    assert len(chunks) == 1
    assert chunks[0] == text


def test_chunking_paragraph_grouping():
    p1 = "Paragraph 1: Cleanroom sterilization standards must be maintained at all times."
    p2 = "Paragraph 2: Air pressure gradients between Grade B and Grade C must exceed 15 Pa."
    p3 = "Paragraph 3: Autoclave validation cycles must be run bi-weekly."

    text = f"{p1}\n\n{p2}\n\n{p3}"
    # Target large enough to hold all 3
    chunks = ChunkingService.chunk_text(text, target_chunk_chars=1000)
    assert len(chunks) == 1
    assert p1 in chunks[0] and p3 in chunks[0]

    # Target smaller so it splits
    chunks_split = ChunkingService.chunk_text(text, target_chunk_chars=120, overlap_chars=20)
    assert len(chunks_split) >= 2


def test_chunking_long_paragraph_sentence_split():
    long_sentences = [
        f"Sentence {i} outlines the strict protocol requirements for batch release number {i}."
        for i in range(20)
    ]
    long_para = " ".join(long_sentences)
    chunks = ChunkingService.chunk_text(long_para, target_chunk_chars=300, overlap_chars=50)

    assert len(chunks) > 1
    # Check that all sentences were retained
    combined = " ".join(chunks)
    for i in [0, 5, 10, 15, 19]:
        assert f"Sentence {i}" in combined
