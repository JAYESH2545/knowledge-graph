from __future__ import annotations

import io
import zipfile

from docx import Document as load_docx
from docx.opc.exceptions import PackageNotFoundError
from docx.table import Table
from docx.text.paragraph import Paragraph

from memory_ai.ingestion.exceptions import EmptyDocumentError, MalformedDocumentError
from memory_ai.ingestion.types import ExtractedSegment, LoadedDocument, ParsedDocument


def _extract_table_lines(table: Table) -> list[str]:
    lines: list[str] = []
    for row in table.rows:
        cells = [cell.text.strip() for cell in row.cells]
        non_empty = [cell for cell in cells if cell]
        if non_empty:
            lines.append(" | ".join(non_empty))
    return lines


def parse_docx(document: LoadedDocument) -> ParsedDocument:
    """Extract paragraph and table text in reading order from DOCX bytes."""
    try:
        doc = load_docx(io.BytesIO(document.raw_bytes))
    except (
        PackageNotFoundError,
        zipfile.BadZipFile,
        KeyError,
        ValueError,
        OSError,
    ) as exc:
        raise MalformedDocumentError("Malformed or unreadable DOCX document.") from exc

    blocks: list[str] = []
    for item in doc.iter_inner_content():
        if isinstance(item, Paragraph):
            text = item.text.strip()
            if text:
                blocks.append(text)
        elif isinstance(item, Table):
            blocks.extend(_extract_table_lines(item))

    combined = "\n\n".join(blocks)
    if not combined.strip():
        raise EmptyDocumentError("DOCX document contains no extractable text.")

    return ParsedDocument(
        source_type=document.source_type,
        filename=document.filename,
        segments=[ExtractedSegment(text=combined, page_number=None)],
        metadata=dict(document.metadata),
    )
