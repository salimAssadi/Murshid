"""Extract plain text from supported document types."""

from io import BytesIO
from pathlib import Path

from app.core.exceptions import ValidationAppError


class ExtractionService:
    SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf"}

    def extract(self, *, storage_path: str, filename: str) -> tuple[str, list[int | None]]:
        """
        Returns:
            text: full extracted text
            page_map: optional page number per character-block marker (best-effort for PDF)
        """
        extension = Path(filename).suffix.lower()
        if extension not in self.SUPPORTED_EXTENSIONS:
            raise ValidationAppError(
                f"Unsupported file type '{extension}'. Allowed: .txt, .md, .pdf"
            )

        raw = Path(storage_path).read_bytes()
        if extension in {".txt", ".md"}:
            text = raw.decode("utf-8", errors="ignore").strip()
            return text, []

        return self._extract_pdf(raw)

    def _extract_pdf(self, raw: bytes) -> tuple[str, list[int | None]]:
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise ValidationAppError(
                "PDF support requires pypdf. Rebuild the Docker image or install pypdf."
            ) from exc

        reader = PdfReader(BytesIO(raw))
        pages: list[str] = []
        page_markers: list[int | None] = []
        for index, page in enumerate(reader.pages, start=1):
            page_text = (page.extract_text() or "").strip()
            if not page_text:
                continue
            pages.append(page_text)
            page_markers.append(index)
        text = "\n\n".join(pages).strip()
        return text, page_markers
