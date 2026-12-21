from __future__ import annotations

import io
import uuid

import docx
import pytest

from memory_ai.db.models.passage import build_passage_id
from memory_ai.ingestion import (
    DocumentTooLargeError,
    EmptyDocumentError,
    InvalidChunkConfigError,
    MalformedDocumentError,
    UnsupportedDocumentTypeError,
    chunk_document,
    load_plain_text,
    load_uploaded_bytes,
    normalize_document,
    normalize_text,
    parse_document,
)
from memory_ai.ingestion.loaders.document_loader import sanitize_filename


def make_pdf_bytes(pages: list[str]) -> bytes:
    """Build a minimal valid multi-page PDF containing extractable text."""
    objects: list[bytes] = []
    # 1: Catalog, 2: Pages, 3: Font, then per page: (page obj, content stream)
    page_obj_ids: list[int] = []
    next_id = 4
    page_entries: list[tuple[int, int, str]] = []
    for text in pages:
        page_id = next_id
        content_id = next_id + 1
        next_id += 2
        page_obj_ids.append(page_id)
        page_entries.append((page_id, content_id, text))

    objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    kids = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    objects.append(
        f"2 0 obj\n<< /Type /Pages /Kids [{kids}] /Count {len(page_obj_ids)} >>\nendobj\n".encode(
            "ascii"
        )
    )
    objects.append(
        b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"
    )

    for page_id, content_id, text in page_entries:
        escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream = f"BT\n/F1 12 Tf\n72 720 Td\n({escaped}) Tj\nET\n".encode("ascii")
        objects.append(
            (
                f"{page_id} 0 obj\n"
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>\n"
                f"endobj\n"
            ).encode("ascii")
        )
        objects.append(
            (
                f"{content_id} 0 obj\n"
                f"<< /Length {len(stream)} >>\nstream\n"
            ).encode("ascii")
            + stream
            + b"endstream\nendobj\n"
        )

    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets: list[int] = [0]
    for obj in objects:
        offsets.append(buf.tell())
        buf.write(obj)

    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    buf.write(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        buf.write(f"{offset:010d} 00000 n \n".encode("ascii"))

    buf.write(
        (
            f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return buf.getvalue()


def make_docx_bytes(paragraphs: list[str], table_rows: list[list[str]] | None = None) -> bytes:
    document = docx.Document()
    for para in paragraphs:
        document.add_paragraph(para)
    if table_rows:
        table = document.add_table(rows=len(table_rows), cols=len(table_rows[0]))
        for r_idx, row in enumerate(table_rows):
            for c_idx, cell_text in enumerate(row):
                table.cell(r_idx, c_idx).text = cell_text
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


def test_txt_loading_parsing_and_normalization() -> None:
    loaded = load_uploaded_bytes(
        b"\xef\xbb\xbfLine one\x00?\r\n".replace(b"\x00?", b"   two\r\n\r\n\r\nLine three  "),
        filename="../nested/notes.txt",
        max_size_bytes=1024,
    )
    assert loaded.filename == "notes.txt"
    assert loaded.source_type == "txt"

    parsed = parse_document(loaded)
    normalized = normalize_document(parsed)
    assert len(normalized.segments) == 1
    assert normalized.segments[0].text == "Line one two\n\nLine three"


def test_filename_sanitization_handles_windows_paths_and_rejects_controls() -> None:
    assert sanitize_filename(r"..\private\notes.txt") == "notes.txt"
    with pytest.raises(MalformedDocumentError, match="control characters"):
        sanitize_filename("bad\x00name.txt")


def test_pdf_extraction_preserves_page_provenance_and_never_crosses_pages() -> None:
    pdf_bytes = make_pdf_bytes(
        [
            "Page one alpha beta gamma delta epsilon.",
            "Page two zeta eta theta iota kappa.",
        ]
    )
    loaded = load_uploaded_bytes(pdf_bytes, filename="multi.pdf", max_size_bytes=100_000)
    parsed = parse_document(loaded)
    assert parsed.metadata["page_count"] == 2
    assert [seg.page_number for seg in parsed.segments] == [1, 2]

    normalized = normalize_document(parsed)
    passages = chunk_document(normalized, chunk_size=24, chunk_overlap=6)
    assert len(passages) >= 4
    page_one_passages = [p for p in passages if p.page_number == 1]
    page_two_passages = [p for p in passages if p.page_number == 2]
    assert page_one_passages and page_two_passages
    assert all("Page two" not in p.text for p in page_one_passages)
    assert all("Page one" not in p.text for p in page_two_passages)
    assert [p.chunk_index for p in passages] == list(range(len(passages)))


def test_docx_extraction_reads_paragraphs_and_tables() -> None:
    docx_bytes = make_docx_bytes(
        paragraphs=["Project Memory Overview"],
        table_rows=[["Component", "Role"], ["PostgreSQL", "Persistent storage"]],
    )
    loaded = load_uploaded_bytes(docx_bytes, filename="spec.docx", max_size_bytes=100_000)
    parsed = parse_document(loaded)
    normalized = normalize_document(parsed)
    text = normalized.segments[0].text
    assert "Project Memory Overview" in text
    assert "PostgreSQL | Persistent storage" in text


def test_chunking_overlap_and_stable_passage_ids() -> None:
    text = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu"
    loaded = load_plain_text(text, filename="overlap.txt", max_size_bytes=10_000)
    normalized = normalize_document(parse_document(loaded))
    passages = chunk_document(normalized, chunk_size=25, chunk_overlap=8)

    assert len(passages) >= 3
    # Adjacent chunks should share overlapping content.
    first_tail_words = set(passages[0].text.split())
    second_words = set(passages[1].text.split())
    assert first_tail_words & second_words

    doc_id = uuid.uuid4()
    assert build_passage_id(doc_id, 0) == build_passage_id(doc_id, 0)
    assert build_passage_id(doc_id, 0) != build_passage_id(doc_id, 1)


def test_loader_and_parser_error_cases() -> None:
    with pytest.raises(UnsupportedDocumentTypeError):
        load_uploaded_bytes(b"hello", filename="script.exe")

    with pytest.raises(EmptyDocumentError):
        load_uploaded_bytes(b"", filename="empty.txt")

    with pytest.raises(EmptyDocumentError):
        load_plain_text("   \n\t  ")

    with pytest.raises(DocumentTooLargeError):
        load_uploaded_bytes(b"0123456789", filename="big.txt", max_size_bytes=5)

    with pytest.raises(MalformedDocumentError):
        parse_document(load_uploaded_bytes(b"\xff\xfe\x00", filename="bad.txt"))

    with pytest.raises(MalformedDocumentError):
        parse_document(load_uploaded_bytes(b"not a pdf", filename="bad.pdf"))

    with pytest.raises(MalformedDocumentError):
        parse_document(load_uploaded_bytes(b"not a docx", filename="bad.docx"))

    empty_pdf = make_pdf_bytes(["   "])
    with pytest.raises(EmptyDocumentError):
        parse_document(load_uploaded_bytes(empty_pdf, filename="blank.pdf"))

    empty_docx = make_docx_bytes([])
    with pytest.raises(EmptyDocumentError):
        parse_document(load_uploaded_bytes(empty_docx, filename="blank.docx"))

    loaded = load_plain_text("hello world", max_size_bytes=1024)
    normalized = normalize_document(parse_document(loaded))
    with pytest.raises(InvalidChunkConfigError):
        chunk_document(normalized, chunk_size=10, chunk_overlap=10)


def test_normalize_text_cleans_whitespace_and_control_chars() -> None:
    assert normalize_text("a\x07\t  b\r\n\r\n\r\nc  ") == "a b\n\nc"
