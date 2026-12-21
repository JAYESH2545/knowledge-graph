from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from memory_ai.ingestion.exceptions import (
    DocumentTooLargeError,
    EmptyDocumentError,
    MalformedDocumentError,
    UnsupportedDocumentTypeError,
)
from memory_ai.ingestion.types import LoadedDocument

EXTENSION_SOURCE_TYPES: dict[str, str] = {
    ".txt": "txt",
    ".pdf": "pdf",
    ".docx": "docx",
}

DEFAULT_MIME_TYPES: dict[str, str] = {
    "text": "text/plain",
    "txt": "text/plain",
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def sanitize_filename(filename: str | None) -> str | None:
    if filename is None:
        return None
    name = Path(filename.strip().replace("\\", "/")).name
    if any(ord(character) < 32 or ord(character) == 127 for character in name):
        raise MalformedDocumentError("Filename must not contain control characters.")
    return name or None


def _validate_size(size_bytes: int, max_size_bytes: int | None) -> None:
    if size_bytes == 0:
        raise EmptyDocumentError("Document contains no data.")
    if max_size_bytes is not None and size_bytes > max_size_bytes:
        raise DocumentTooLargeError(
            f"Document size ({size_bytes} bytes) exceeds limit ({max_size_bytes} bytes)."
        )


def load_uploaded_bytes(
    data: bytes,
    *,
    filename: str | None,
    mime_type: str | None = None,
    max_size_bytes: int | None = None,
    metadata: dict[str, Any] | None = None,
) -> LoadedDocument:
    """Validate an uploaded file payload and wrap it with source metadata."""
    clean_name = sanitize_filename(filename)
    if clean_name is None:
        raise UnsupportedDocumentTypeError("Uploaded file must include a filename.")

    ext = Path(clean_name).suffix.lower()
    source_type = EXTENSION_SOURCE_TYPES.get(ext)
    if source_type is None:
        supported = ", ".join(sorted(EXTENSION_SOURCE_TYPES))
        raise UnsupportedDocumentTypeError(
            f"Unsupported file extension {ext!r}. Supported extensions: {supported}."
        )

    size_bytes = len(data)
    _validate_size(size_bytes, max_size_bytes)

    return LoadedDocument(
        source_type=source_type,
        raw_bytes=data,
        filename=clean_name,
        mime_type=mime_type or DEFAULT_MIME_TYPES[source_type],
        size_bytes=size_bytes,
        content_hash=hashlib.sha256(data).hexdigest(),
        metadata=dict(metadata or {}),
    )


def load_plain_text(
    text: str,
    *,
    filename: str | None = None,
    max_size_bytes: int | None = None,
    metadata: dict[str, Any] | None = None,
) -> LoadedDocument:
    """Validate plain text input and wrap it as a ``LoadedDocument``."""
    if not text.strip():
        raise EmptyDocumentError("Text content must not be empty.")

    raw_bytes = text.encode("utf-8")
    _validate_size(len(raw_bytes), max_size_bytes)

    return LoadedDocument(
        source_type="text",
        raw_bytes=raw_bytes,
        filename=sanitize_filename(filename),
        mime_type=DEFAULT_MIME_TYPES["text"],
        size_bytes=len(raw_bytes),
        content_hash=hashlib.sha256(raw_bytes).hexdigest(),
        metadata=dict(metadata or {}),
    )
