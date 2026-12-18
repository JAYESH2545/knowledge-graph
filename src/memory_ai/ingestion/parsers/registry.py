from __future__ import annotations

from collections.abc import Callable

from memory_ai.ingestion.exceptions import UnsupportedDocumentTypeError
from memory_ai.ingestion.parsers.docx_parser import parse_docx
from memory_ai.ingestion.parsers.pdf_parser import parse_pdf
from memory_ai.ingestion.parsers.txt_parser import parse_txt
from memory_ai.ingestion.types import LoadedDocument, ParsedDocument

ParserFunc = Callable[[LoadedDocument], ParsedDocument]

_PARSERS: dict[str, ParserFunc] = {
    "text": parse_txt,
    "txt": parse_txt,
    "pdf": parse_pdf,
    "docx": parse_docx,
}


def parse_document(document: LoadedDocument) -> ParsedDocument:
    """Dispatch a loaded document to the parser matching its ``source_type``."""
    parser = _PARSERS.get(document.source_type)
    if parser is None:
        raise UnsupportedDocumentTypeError(
            f"No parser registered for source type {document.source_type!r}."
        )
    return parser(document)
