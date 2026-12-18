from __future__ import annotations

import io

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from memory_ai.ingestion.exceptions import EmptyDocumentError, MalformedDocumentError
from memory_ai.ingestion.types import ExtractedSegment, LoadedDocument, ParsedDocument


def parse_pdf(document: LoadedDocument) -> ParsedDocument:
    """Extract per-page text segments from PDF bytes while preserving page numbers."""
    try:
        reader = PdfReader(io.BytesIO(document.raw_bytes))
    except (PdfReadError, ValueError, EOFError, OSError) as exc:
        raise MalformedDocumentError("Malformed or unreadable PDF document.") from exc

    if reader.is_encrypted:
        try:
            decrypted = reader.decrypt("")
        except Exception as exc:
            raise MalformedDocumentError("Encrypted PDF cannot be read.") from exc
        if not decrypted:
            raise MalformedDocumentError("Encrypted PDF requires a password.")

    segments: list[ExtractedSegment] = []
    try:
        total_pages = len(reader.pages)
        for page_number, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text() or ""
            if page_text.strip():
                segments.append(
                    ExtractedSegment(
                        text=page_text,
                        page_number=page_number,
                    )
                )
    except (PdfReadError, ValueError, KeyError, TypeError, EOFError, OSError) as exc:
        raise MalformedDocumentError("Failed while extracting text from PDF.") from exc

    if not segments:
        raise EmptyDocumentError("PDF document contains no extractable text.")

    metadata = {**document.metadata, "page_count": total_pages}
    return ParsedDocument(
        source_type=document.source_type,
        filename=document.filename,
        segments=segments,
        metadata=metadata,
    )
