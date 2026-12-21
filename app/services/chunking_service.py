"""Split extracted text into retrieval-friendly chunks."""

from app.core.config import get_settings


class ChunkingService:
    def __init__(self) -> None:
        settings = get_settings()
        self.chunk_size = settings.chunk_size
        self.chunk_overlap = settings.chunk_overlap

    def chunk_text(
        self,
        text: str,
        *,
        page_markers: list[int | None] | None = None,
    ) -> list[dict]:
        cleaned = " ".join(text.split())
        if not cleaned:
            return []

        # Prefer paragraph splits when possible, then hard-split long parts.
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        if not paragraphs:
            paragraphs = [cleaned]

        pieces: list[str] = []
        for paragraph in paragraphs:
            if len(paragraph) <= self.chunk_size:
                pieces.append(paragraph)
            else:
                pieces.extend(self._split_long(paragraph))

        pages = self._pages_from_markers(text, page_markers)
        if pages is not None:
            return self.chunk_pages(pages)

        chunks: list[dict] = []
        for index, content in enumerate(pieces):
            chunks.append(
                {
                    "chunk_index": index,
                    "content": content,
                    "token_count": max(1, len(content) // 4),
                    "page_number": None,
                }
            )
        return chunks

    def chunk_pages(self, pages: list[tuple[int | None, str]]) -> list[dict]:
        """Chunk each source page independently so page numbers stay attached."""
        chunks: list[dict] = []
        chunk_index = 0
        for page_number, page_text in pages:
            page_chunks = self.chunk_text(page_text)
            for item in page_chunks:
                chunks.append(
                    {
                        "chunk_index": chunk_index,
                        "content": item["content"],
                        "token_count": item["token_count"],
                        "page_number": page_number,
                    }
                )
                chunk_index += 1
        return chunks

    def _pages_from_markers(
        self,
        text: str,
        page_markers: list[int | None] | None,
    ) -> list[tuple[int | None, str]] | None:
        if not page_markers:
            return None
        pages = [part.strip() for part in text.split("\n\n") if part.strip()]
        if len(pages) != len(page_markers):
            return None
        return list(zip(page_markers, pages, strict=True))

    def _split_long(self, text: str) -> list[str]:
        parts: list[str] = []
        start = 0
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            parts.append(text[start:end])
            if end >= len(text):
                break
            start = max(0, end - self.chunk_overlap)
        return parts
