from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class LoadedDocument:
    """Validated raw document payload ready for parsing."""

    source_type: str
    raw_bytes: bytes
    filename: str | None
    mime_type: str | None
    size_bytes: int
    content_hash: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ExtractedSegment:
    """Logical text segment extracted from a document (e.g. a PDF page)."""

    text: str
    page_number: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ParsedDocument:
    """Structured extracted text segments preserving source metadata."""

    source_type: str
    filename: str | None
    segments: list[ExtractedSegment]
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ChunkedPassage:
    """Normalized passage chunk ready for database persistence."""

    chunk_index: int
    text: str
    page_number: int | None
    filename: str | None
    char_count: int
    metadata: dict[str, Any] = field(default_factory=dict)
