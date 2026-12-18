from __future__ import annotations

from memory_ai.ingestion.exceptions import EmptyDocumentError, MalformedDocumentError
from memory_ai.ingestion.types import ExtractedSegment, LoadedDocument, ParsedDocument


def parse_txt(document: LoadedDocument) -> ParsedDocument:
    """Decode UTF-8 plain text bytes into a single-segment ``ParsedDocument``."""
    if b"\x00" in document.raw_bytes:
        raise MalformedDocumentError("Text file contains binary NUL bytes.")

    try:
        decoded = document.raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise MalformedDocumentError("Text file is not valid UTF-8.") from exc

    if not decoded.strip():
        raise EmptyDocumentError("Text document contains no readable text.")

    return ParsedDocument(
        source_type=document.source_type,
        filename=document.filename,
        segments=[ExtractedSegment(text=decoded, page_number=None)],
        metadata=dict(document.metadata),
    )
