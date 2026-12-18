from __future__ import annotations

import re
import unicodedata

from memory_ai.ingestion.exceptions import EmptyDocumentError
from memory_ai.ingestion.types import ExtractedSegment, ParsedDocument

_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_HORIZONTAL_SPACE_RE = re.compile(r"[ \t]+")
_TRAILING_SPACE_RE = re.compile(r" *\n *")
_EXCESS_NEWLINES_RE = re.compile(r"\n{3,}")


def normalize_text(text: str) -> str:
    """Clean Unicode, control characters, and erratic whitespace while keeping paragraphs."""
    normalized = unicodedata.normalize("NFKC", text)
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
    normalized = _CONTROL_CHAR_RE.sub("", normalized)
    normalized = _HORIZONTAL_SPACE_RE.sub(" ", normalized)
    normalized = _TRAILING_SPACE_RE.sub("\n", normalized)
    normalized = _EXCESS_NEWLINES_RE.sub("\n\n", normalized)
    return normalized.strip()


def normalize_document(parsed: ParsedDocument) -> ParsedDocument:
    """Normalize all extracted segments while preserving page numbers and metadata."""
    cleaned_segments: list[ExtractedSegment] = []
    for segment in parsed.segments:
        cleaned_text = normalize_text(segment.text)
        if cleaned_text:
            cleaned_segments.append(
                ExtractedSegment(
                    text=cleaned_text,
                    page_number=segment.page_number,
                    metadata=dict(segment.metadata),
                )
            )

    if not cleaned_segments:
        raise EmptyDocumentError("Document contains no readable text after normalization.")

    return ParsedDocument(
        source_type=parsed.source_type,
        filename=parsed.filename,
        segments=cleaned_segments,
        metadata=dict(parsed.metadata),
    )
