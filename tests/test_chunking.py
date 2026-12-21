"""Chunk page metadata must follow the source page, not the chunk index."""

from app.services.chunking_service import ChunkingService


def test_pdf_chunks_keep_source_page_when_a_page_splits() -> None:
    chunking = ChunkingService()
    page_one = "Vacation policy. " + ("Employees receive paid leave. " * 40)
    page_two = "Approvals. Requests must be approved by a manager."
    text = f"{page_one}\n\n{page_two}"

    chunks = chunking.chunk_text(text, page_markers=[1, 2])

    assert len(chunks) >= 3
    assert chunks[0]["page_number"] == 1
    assert chunks[1]["page_number"] == 1
    assert chunks[-1]["page_number"] == 2
    assert "manager" in chunks[-1]["content"]
