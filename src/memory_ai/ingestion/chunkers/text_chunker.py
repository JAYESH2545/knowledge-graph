from __future__ import annotations

from typing import Any

from memory_ai.ingestion.exceptions import EmptyDocumentError, InvalidChunkConfigError
from memory_ai.ingestion.types import ChunkedPassage, ExtractedSegment, ParsedDocument


def validate_chunk_config(chunk_size: int, chunk_overlap: int) -> None:
    if chunk_size <= 0:
        raise InvalidChunkConfigError("chunk_size must be greater than 0.")
    if chunk_overlap < 0:
        raise InvalidChunkConfigError("chunk_overlap must be greater than or equal to 0.")
    if chunk_overlap >= chunk_size:
        raise InvalidChunkConfigError("chunk_overlap must be smaller than chunk_size.")


def _find_split_end(text: str, start: int, max_end: int) -> int:
    """Prefer splitting at a natural boundary within the second half of the window."""
    if max_end >= len(text):
        return len(text)

    min_end = start + max(1, (max_end - start) // 2)
    for delimiter in ("\n\n", "\n", ". ", " "):
        idx = text.rfind(delimiter, min_end, max_end)
        if idx != -1:
            return idx + (1 if delimiter == ". " else 0)
    return max_end


def _chunk_segment_text(
    text: str,
    *,
    chunk_size: int,
    chunk_overlap: int,
) -> list[tuple[int, int, str]]:
    length = len(text)
    if length <= chunk_size:
        return [(0, length, text)]

    spans: list[tuple[int, int, str]] = []
    start = 0
    while start < length:
        max_end = min(length, start + chunk_size)
        end = _find_split_end(text, start, max_end)
        piece = text[start:end].strip()
        if piece:
            spans.append((start, end, piece))

        if end >= length:
            break

        next_start = max(start + 1, end - chunk_overlap)
        while next_start < length and text[next_start].isspace():
            next_start += 1
        start = next_start

    return spans


def chunk_segments(
    segments: list[ExtractedSegment],
    *,
    chunk_size: int,
    chunk_overlap: int,
    filename: str | None = None,
    base_metadata: dict[str, Any] | None = None,
) -> list[ChunkedPassage]:
    """Split normalized segments into overlapping passages without crossing page boundaries."""
    validate_chunk_config(chunk_size, chunk_overlap)

    passages: list[ChunkedPassage] = []
    chunk_index = 0
    common_metadata = dict(base_metadata or {})

    for segment in segments:
        for char_start, char_end, piece in _chunk_segment_text(
            segment.text,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        ):
            passage_meta: dict[str, Any] = {
                **common_metadata,
                **segment.metadata,
                "char_start": char_start,
                "char_end": char_end,
            }
            if segment.page_number is not None:
                passage_meta["page_number"] = segment.page_number

            passages.append(
                ChunkedPassage(
                    chunk_index=chunk_index,
                    text=piece,
                    page_number=segment.page_number,
                    filename=filename,
                    char_count=len(piece),
                    metadata=passage_meta,
                )
            )
            chunk_index += 1

    if not passages:
        raise EmptyDocumentError("No passages could be produced from document.")
    return passages


def chunk_document(
    document: ParsedDocument,
    *,
    chunk_size: int,
    chunk_overlap: int,
) -> list[ChunkedPassage]:
    """Chunk a normalized ``ParsedDocument`` into traceable ``ChunkedPassage`` items."""
    return chunk_segments(
        document.segments,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        filename=document.filename,
        base_metadata=document.metadata,
    )
