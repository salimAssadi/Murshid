"""Extract plain text from supported document types."""

from io import BytesIO
from pathlib import Path

from app.core.exceptions import ValidationAppError


class ExtractionService:
    SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf"}

    def extract(
        self, *, storage_path: str, filename: str
    ) -> tuple[str, list[tuple[int | None, str]]]:
        """
        Returns:
            text: full extracted text
            pages: (page_number, page_text) pairs. TXT/MD use a single unpaged block.
        """
        extension = Path(filename).suffix.lower()
        if extension not in self.SUPPORTED_EXTENSIONS:
            raise ValidationAppError(
                f"Unsupported file type '{extension}'. Allowed: .txt, .md, .pdf"
            )

        raw = Path(storage_path).read_bytes()
        if extension in {".txt", ".md"}:
            text = raw.decode("utf-8", errors="ignore").strip()
            return text, [(None, text)] if text else []

        return self._extract_pdf(raw)

    def _extract_pdf(self, raw: bytes) -> tuple[str, list[tuple[int | None, str]]]:
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise ValidationAppError(
                "PDF support requires pypdf. Rebuild the Docker image or install pypdf."
            ) from exc

        reader = PdfReader(BytesIO(raw))
        pages: list[tuple[int | None, str]] = []
        for index, page in enumerate(reader.pages, start=1):
            page_text = (page.extract_text() or "").strip()
            if not page_text:
                continue
            pages.append((index, page_text))
        text = "\n\n".join(page_text for _, page_text in pages).strip()
        return text, pages
