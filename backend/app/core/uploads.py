"""Receiving an uploaded file safely (course materials and lab submissions).

Materials are PDF/DOCX. Lab hand-ins may also be source code / plain text
(`stage_upload(..., allow_code=True)`): those must be UTF-8 text without NUL bytes.

`stage_upload()` copies the upload to a staging file block by block (never the whole
file in memory), hashing and counting as it goes. It refuses files that are too big,
empty, or whose first bytes don't match the extension (a renamed .exe is not a PDF).
The caller then checks what it needs (e.g. duplicates) and calls
`get_storage().put(staged.stored_name, staged.path, staged.content_type)`, or
`staged.discard()` if it gives up.
"""

import codecs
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
# Source code and plain text a student may hand in with lab work (checked as UTF-8 text).
CODE_TYPES = frozenset(
    """
    py ipynb c h cpp cc hpp cs java kt kts scala go rs swift dart js jsx ts tsx mjs php rb pl
    lua r m sql sh bat ps1 html htm css scss xml json yaml yml toml ini txt md csv
    asm s hs ml fs ex erl clj lisp scm pas vb
    """.split()
)
TEXT_CONTENT_TYPE = "text/plain; charset=utf-8"
_READ_BLOCK = 1024 * 1024  # 1 MB at a time


def content_type_for(file_type: str) -> str:
    return FILE_TYPES[file_type][1] if file_type in FILE_TYPES else TEXT_CONTENT_TYPE


def is_code(file_type: str) -> bool:
    return file_type in CODE_TYPES


@dataclass
class StagedUpload:
    filename: str  # the name shown to people
    file_type: str  # "pdf" | "docx" | a CODE_TYPES extension
    stored_name: str  # storage key, e.g. "3f9a….pdf" (with an optional prefix)
    path: Path  # staging file
    size: int
    sha256: str

    @property
    def content_type(self) -> str:
        return content_type_for(self.file_type)

    def discard(self) -> None:
        self.path.unlink(missing_ok=True)


def stage_upload(file: UploadFile, prefix: str = "", allow_code: bool = False) -> StagedUpload:
    settings = get_settings()
    filename = (file.filename or "file").replace("\\", "/").split("/")[-1][:255]
    file_type = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    text = allow_code and file_type in CODE_TYPES
    if file_type not in FILE_TYPES and not text:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="unsupported_file_type")
    magic = b"" if text else FILE_TYPES[file_type][0]
    decoder = codecs.getincrementaldecoder("utf-8")() if text else None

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
                if decoder is not None:
                    _check_text(decoder, block)
                sha.update(block)
                out.write(block)
        if decoder is not None:
            _check_text(decoder, b"", final=True)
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


def _check_text(decoder, block: bytes, final: bool = False) -> None:
    """Code / text hand-ins must really be text: UTF-8 and no NUL bytes (no binaries)."""
    try:
        decoded = decoder.decode(block, final)
    except UnicodeDecodeError:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="unsupported_file_type"
        ) from None
    if "\x00" in decoded:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="unsupported_file_type")
