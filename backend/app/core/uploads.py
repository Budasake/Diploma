"""Receiving an uploaded PDF/DOCX safely (course materials and lab submissions).

`stage_upload()` copies the upload to a staging file block by block (never the whole
file in memory), hashing and counting as it goes. It refuses files that are too big,
empty, or whose first bytes don't match the extension (a renamed .exe is not a PDF).
The caller then checks what it needs (e.g. duplicates) and calls
`get_storage().put(staged.stored_name, staged.path, staged.content_type)`, or
`staged.discard()` if it gives up.
"""

import hashlib
import secrets
from dataclasses import dataclass
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

# Extension → (first bytes every such file starts with, content type for downloads).
FILE_TYPES = {
    "pdf": (b"%PDF-", "application/pdf"),
    "docx": (
        b"PK\x03\x04",  # DOCX is a ZIP archive
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ),
}
_READ_BLOCK = 1024 * 1024  # 1 MB at a time


@dataclass
class StagedUpload:
    filename: str  # the name shown to people
    file_type: str  # "pdf" | "docx"
    stored_name: str  # storage key, e.g. "3f9a….pdf" (with an optional prefix)
    path: Path  # staging file
    size: int
    sha256: str

    @property
    def content_type(self) -> str:
        return FILE_TYPES[self.file_type][1]

    def discard(self) -> None:
        self.path.unlink(missing_ok=True)


def stage_upload(file: UploadFile, prefix: str = "") -> StagedUpload:
    settings = get_settings()
    filename = (file.filename or "file").replace("\\", "/").split("/")[-1][:255]
    file_type = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if file_type not in FILE_TYPES:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="unsupported_file_type")
    magic, _ = FILE_TYPES[file_type]

    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{prefix}{secrets.token_hex(16)}.{file_type}"
    path = settings.upload_dir / f"{stored_name}.part"
    max_bytes = settings.max_upload_mb * 1024 * 1024
    sha, size, first = hashlib.sha256(), 0, b""
    try:
        with path.open("wb") as out:
            while block := file.file.read(_READ_BLOCK):
                if not first:
                    first = block[: len(magic)]
                size += len(block)
                if size > max_bytes:
                    raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, detail="file_too_large")
                sha.update(block)
                out.write(block)
        if size == 0:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="empty_file")
        if first != magic:
            raise HTTPException(
                status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="unsupported_file_type"
            )
    except BaseException:
        path.unlink(missing_ok=True)  # don't leave half-saved or rejected files behind
        raise
    return StagedUpload(filename, file_type, stored_name, path, size, sha.hexdigest())
