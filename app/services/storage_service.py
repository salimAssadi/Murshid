"""Filesystem storage for uploaded documents."""

from pathlib import Path
from uuid import uuid4

from app.core.config import get_settings


class StorageService:
    def __init__(self) -> None:
        settings = get_settings()
        self.root = Path(settings.upload_dir)
        self.root.mkdir(parents=True, exist_ok=True)

    def save(self, *, workspace_id: int, filename: str, data: bytes) -> str:
        safe_name = Path(filename).name.replace(" ", "_")
        folder = self.root / f"workspace_{workspace_id}"
        folder.mkdir(parents=True, exist_ok=True)
        stored_name = f"{uuid4().hex}_{safe_name}"
        path = folder / stored_name
        path.write_bytes(data)
        return str(path)

    def delete(self, storage_path: str) -> None:
        path = Path(storage_path)
        if path.exists() and path.is_file():
            path.unlink()
