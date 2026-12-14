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

        chunks: list[dict] = []
        for index, content in enumerate(pieces):
            page_number = None
            if page_markers and index < len(page_markers):
                page_number = page_markers[index]
            chunks.append(
                {
                    "chunk_index": index,
                    "content": content,
                    "token_count": max(1, len(content) // 4),
                    "page_number": page_number,
                }
            )
        return chunks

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
