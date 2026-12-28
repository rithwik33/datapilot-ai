"""Local artifact storage service with streaming SHA-256 and path-traversal protection."""

import hashlib
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path

from fastapi import UploadFile

from app.core.exceptions import DatasetTooLargeError, DatasetValidationError

CHUNK_SIZE = 1024 * 1024  # 1 MiB


@dataclass(frozen=True)
class StoredTempFile:
    """Result of streaming an upload to a temporary file."""

    temp_path: Path
    size_bytes: int
    sha256_checksum: str


class StorageService:
    """Manages immutable raw dataset storage safely inside a configured root directory."""

    def __init__(self, storage_root: str | Path) -> None:
        self.root = Path(storage_root).resolve()
        self.raw_dir = self.root / "raw"
        self.versions_dir = self.root / "versions"
        self.temp_dir = self.root / "temp"
        for directory in (self.raw_dir, self.versions_dir, self.temp_dir):
            directory.mkdir(parents=True, exist_ok=True)

    def _ensure_contained(self, target: Path) -> Path:
        """Resolve target and guarantee it remains inside storage root without symlink escape."""
        resolved = target.resolve()
        if resolved != self.root and self.root not in resolved.parents:
            raise DatasetValidationError("Invalid storage path outside configured storage root.")
        # Check intermediate components for symlinks pointing outside root
        cur = target
        while cur != self.root and cur != cur.parent:
            if cur.is_symlink():
                raise DatasetValidationError("Symbolic links are not allowed in dataset storage.")
            cur = cur.parent
        return resolved

    def resolve_relative_path(self, relative_ref: str) -> Path:
        """Resolve a stored relative reference safely to a local file path."""
        rel = Path(relative_ref)
        if rel.is_absolute() or ".." in rel.parts:
            raise DatasetValidationError("Invalid relative storage reference.")
        candidate = self.root / rel
        return self._ensure_contained(candidate)

    async def stream_to_temp(
        self, upload_file: UploadFile, max_size_bytes: int, extension: str
    ) -> StoredTempFile:
        """Stream an upload to a temp file while enforcing max size and computing SHA-256."""
        temp_name = f"{uuid.uuid4().hex}.{extension.lstrip('.')}"
        temp_path = self._ensure_contained(self.temp_dir / temp_name)

        hasher = hashlib.sha256()
        total_bytes = 0

        try:
            with temp_path.open("wb") as handle:
                while True:
                    chunk = await upload_file.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    total_bytes += len(chunk)
                    if total_bytes > max_size_bytes:
                        max_mb = max_size_bytes // (1024 * 1024)
                        raise DatasetTooLargeError(
                            f"File exceeds maximum allowed size of {max_mb} MB.",
                            details={"max_size_bytes": max_size_bytes},
                        )
                    hasher.update(chunk)
                    handle.write(chunk)
        except Exception:
            self.remove_file(temp_path)
            raise

        if total_bytes == 0:
            self.remove_file(temp_path)
            raise DatasetValidationError("Uploaded file is empty.")

        return StoredTempFile(
            temp_path=temp_path,
            size_bytes=total_bytes,
            sha256_checksum=hasher.hexdigest(),
        )

    def promote_temp_to_raw(
        self, temp_path: Path, dataset_id: uuid.UUID, file_format: str
    ) -> str:
        """Atomically promote a validated temp file to immutable raw/{dataset_id}/original.{ext}."""
        dataset_dir = self._ensure_contained(self.raw_dir / str(dataset_id))
        dataset_dir.mkdir(parents=True, exist_ok=True)
        dest = self._ensure_contained(dataset_dir / f"original.{file_format}")
        if dest.exists():
            raise DatasetValidationError(
                "Original dataset file already exists and cannot be overwritten."
            )
        shutil.move(str(temp_path), str(dest))
        return f"raw/{dataset_id}/original.{file_format}"

    def delete_dataset_artifacts(self, dataset_id: uuid.UUID) -> None:
        """Remove all managed artifact directories for a deleted dataset."""
        for base in (self.raw_dir, self.versions_dir):
            target = base / str(dataset_id)
            if not target.exists():
                continue
            contained = self._ensure_contained(target)
            shutil.rmtree(contained, ignore_errors=True)

    def remove_file(self, path: Path) -> None:
        """Best-effort removal of a temporary file."""
        try:
            if path.exists() and not path.is_symlink():
                path.unlink()
        except OSError:
            pass
