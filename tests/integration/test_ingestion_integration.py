from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from memory_ai.core.config import settings
from memory_ai.db.repositories import DocumentRepository, PassageRepository
from memory_ai.schemas.document import TextDocumentIngestRequest
from memory_ai.schemas.user import UserCreate
from memory_ai.services import DocumentService, UserService
from tests.unit.test_ingestion_unit import make_docx_bytes, make_pdf_bytes


def test_openapi_includes_document_endpoints(client: TestClient) -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    expected = {
        "/documents/upload",
        "/documents/text",
        "/documents",
        "/documents/{document_id}",
        "/documents/{document_id}/status",
        "/documents/{document_id}/process",
        "/documents/{document_id}/passages",
    }
    assert expected.issubset(paths.keys())


def test_upload_txt_pdf_docx_and_retrieve_passages(client: TestClient) -> None:
    user_id = client.post("/users", json={}).json()["id"]

    # 1. TXT upload
    txt_resp = client.post(
        "/documents/upload",
        data={"user_id": user_id, "chunk_size": "30", "chunk_overlap": "5"},
        files={
            "file": (
                "notes.txt",
                b"First paragraph about memory.\n\nSecond paragraph about graphs.",
                "text/plain",
            )
        },
    )
    assert txt_resp.status_code == 201
    txt_data = txt_resp.json()
    assert txt_data["document"]["source_type"] == "txt"
    assert txt_data["document"]["filename"] == "notes.txt"
    assert txt_data["passage_count"] >= 2
    assert all(p["filename"] == "notes.txt" for p in txt_data["passages"])

    # 2. Multi-page PDF upload preserving page numbers
    pdf_bytes = make_pdf_bytes(
        [
            "Page one discusses HippoRAG memory architecture.",
            "Page two covers Personalized PageRank scoring.",
        ]
    )
    pdf_resp = client.post(
        "/documents/upload",
        data={"user_id": user_id, "title": "HippoRAG Notes"},
        files={"file": ("hipporag.pdf", pdf_bytes, "application/pdf")},
    )
    assert pdf_resp.status_code == 201
    pdf_data = pdf_resp.json()
    pdf_doc_id = pdf_data["document"]["id"]
    assert pdf_data["document"]["source_type"] == "pdf"
    assert pdf_data["document"]["title"] == "HippoRAG Notes"
    assert pdf_data["document"]["source_metadata"]["page_count"] == 2
    assert [p["page_number"] for p in pdf_data["passages"]] == [1, 2]
    assert all(p["document_id"] == pdf_doc_id for p in pdf_data["passages"])
    assert all(p["filename"] == "hipporag.pdf" for p in pdf_data["passages"])

    # 3. DOCX upload
    docx_bytes = make_docx_bytes(
        paragraphs=["Semantic memory stores factual knowledge."],
        table_rows=[["Type", "Purpose"], ["Episodic", "Event history"]],
    )
    docx_resp = client.post(
        "/documents/upload",
        data={"user_id": user_id},
        files={
            "file": (
                "memory_types.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert docx_resp.status_code == 201
    assert docx_resp.json()["document"]["source_type"] == "docx"

    # 4. List documents with pagination and filter
    list_resp = client.get(f"/documents?user_id={user_id}&limit=2&offset=0")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 3
    assert len(list_resp.json()["items"]) == 2

    pdf_only = client.get(f"/documents?user_id={user_id}&source_type=pdf")
    assert pdf_only.status_code == 200
    assert pdf_only.json()["total"] == 1
    assert pdf_only.json()["items"][0]["id"] == pdf_doc_id

    # 5. Get single document and paginated passages
    doc_resp = client.get(f"/documents/{pdf_doc_id}?user_id={user_id}")
    assert doc_resp.status_code == 200
    assert doc_resp.json()["filename"] == "hipporag.pdf"

    passages_p1 = client.get(
        f"/documents/{pdf_doc_id}/passages?user_id={user_id}&limit=1&offset=0"
    )
    assert passages_p1.status_code == 200
    assert passages_p1.json()["total"] == 2
    assert passages_p1.json()["items"][0]["page_number"] == 1

    passages_p2 = client.get(
        f"/documents/{pdf_doc_id}/passages?user_id={user_id}&limit=1&offset=1"
    )
    assert passages_p2.status_code == 200
    assert passages_p2.json()["items"][0]["page_number"] == 2


def test_ingest_plain_text_and_cross_user_isolation(client: TestClient) -> None:
    user_a = client.post("/users", json={}).json()["id"]
    user_b = client.post("/users", json={}).json()["id"]

    resp = client.post(
        "/documents/text",
        json={
            "user_id": user_a,
            "title": "Architecture Note",
            "filename": "architecture.txt",
            "text": "One two three four five six seven eight nine ten.",
            "source_metadata": {"origin": "api-test"},
            "chunk_size": 25,
            "chunk_overlap": 5,
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    doc_id = data["document"]["id"]
    assert data["document"]["source_type"] == "text"
    assert data["document"]["source_metadata"]["origin"] == "api-test"
    assert data["passage_count"] >= 2

    # User B cannot access User A's document or passages.
    assert client.get(f"/documents/{doc_id}?user_id={user_b}").status_code == 404
    assert client.get(f"/documents/{doc_id}/status?user_id={user_b}").status_code == 404
    assert client.get(f"/documents/{doc_id}/passages?user_id={user_b}").status_code == 404

    # Missing / invalid document IDs.
    assert client.get(f"/documents/{uuid.uuid4()}?user_id={user_a}").status_code == 404
    assert client.get(f"/documents/not-a-uuid?user_id={user_a}").status_code == 422


def test_upload_validation_errors(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user_id = client.post("/users", json={}).json()["id"]

    unsupported = client.post(
        "/documents/upload",
        data={"user_id": user_id},
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert unsupported.status_code == 415

    empty_file = client.post(
        "/documents/upload",
        data={"user_id": user_id},
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    assert empty_file.status_code == 201
    assert empty_file.json()["document"]["processing_status"] == "failed"
    assert "no readable text" in empty_file.json()["document"]["processing_error"].lower()

    malformed_pdf = client.post(
        "/documents/upload",
        data={"user_id": user_id},
        files={"file": ("corrupt.pdf", b"not-a-pdf", "application/pdf")},
    )
    assert malformed_pdf.status_code == 201
    assert malformed_pdf.json()["document"]["processing_status"] == "failed"
    assert "malformed" in malformed_pdf.json()["document"]["processing_error"].lower()

    bad_chunk = client.post(
        "/documents/text",
        json={
            "user_id": user_id,
            "text": "Valid text content",
            "chunk_size": 20,
            "chunk_overlap": 20,
        },
    )
    assert bad_chunk.status_code == 400

    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_BYTES", 10)
    too_large = client.post(
        "/documents/upload",
        data={"user_id": user_id},
        files={"file": ("large.txt", b"01234567890", "text/plain")},
    )
    assert too_large.status_code == 413

    long_filename = client.post(
        "/documents/upload",
        data={"user_id": user_id},
        files={"file": (f"{'x' * 501}.txt", b"valid text", "text/plain")},
    )
    assert long_filename.status_code == 422


def test_document_ingestion_records_failed_processing_state(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = UserService(db_session).create_user(UserCreate())
    doc_service = DocumentService(db_session)

    def fail_synchronize(_self: object, _document_id: object, _passages: object) -> None:
        raise RuntimeError("Simulated passage insert failure")

    monkeypatch.setattr(PassageRepository, "synchronize_for_document", fail_synchronize)

    document, passages, duplicate = doc_service.ingest_text(
        TextDocumentIngestRequest(
            user_id=user.id,
            text="This document write should record its failure.",
            title="Processing Failure Check",
        )
    )

    assert document.processing_status == "failed"
    assert duplicate is False
    assert "failed unexpectedly" in document.processing_error.lower()
    assert "simulated passage insert failure" not in document.processing_error.lower()
    assert passages == []
    assert DocumentRepository(db_session).count_by_user(user.id) == 1
