from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from memory_ai.api.routes.documents import get_document_service
from memory_ai.api.routes.messages import get_assistant_service
from memory_ai.core.ai_errors import AIProviderError
from memory_ai.db.models.document import Document
from memory_ai.db.models.passage import Passage
from memory_ai.db.repositories import DocumentRepository, PassageRepository
from memory_ai.main import app
from memory_ai.retrieval.service import RetrievalService
from memory_ai.schemas.conversation import ConversationCreate
from memory_ai.schemas.document import TextDocumentIngestRequest
from memory_ai.schemas.message import MessageCreate
from memory_ai.schemas.user import UserCreate
from memory_ai.services.assistant_service import AssistantService
from memory_ai.services.conversation_service import ConversationService
from memory_ai.services.document_service import DocumentService
from memory_ai.services.message_service import MessageService
from memory_ai.services.user_service import UserService
from tests.unit.test_ingestion_unit import make_pdf_bytes


class KeywordEmbeddingService:
    dimension = 3

    def __init__(self, model: str = "test-embeddings") -> None:
        self.model = model
        self.calls = 0

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        self.calls += 1
        return [
            [1.0, 0.0, 0.0] if "orchid" in text.lower() else [0.0, 1.0, 0.0]
            for text in texts
        ]


class RecordingLLM:
    def __init__(self) -> None:
        self.messages: list[dict[str, str]] = []

    def generate(self, messages: list[dict[str, str]]) -> str:
        self.messages = messages
        return "The calibration code is ORCHID-47 [S1]."


class UnavailableEmbeddingService:
    model = "nomic-embed-text"
    dimension = 768

    def embed_texts(self, _texts: list[str]) -> list[list[float]]:
        raise AIProviderError(
            "Cannot reach local Ollama at the configured loopback address."
        )


def test_document_embeddings_retrieval_sources_and_conversation_context(
    db_session: Session,
) -> None:
    users = UserService(db_session)
    user_a = users.create_user(UserCreate(display_name="A"))
    user_b = users.create_user(UserCreate(display_name="B"))
    embeddings = KeywordEmbeddingService()
    payload = TextDocumentIngestRequest(
        user_id=user_a.id,
        title="Observatory note",
        text="The observatory calibration code is ORCHID-47.",
    )
    document_a, passages, duplicate_a = DocumentService(
        db_session,
        embedding_service=embeddings,
    ).ingest_text(payload)
    document_b, _, duplicate_b = DocumentService(
        db_session,
        embedding_service=embeddings,
    ).ingest_text(payload.model_copy(update={"user_id": user_b.id}))

    assert duplicate_a is False
    assert duplicate_b is False
    assert document_a.processing_status == "completed"
    assert document_a.extracted_characters == len(payload.text)
    assert document_a.chunk_count == len(passages) == 1
    assert document_a.embedding_count == 1
    assert passages[0].embedding_model == embeddings.model
    assert passages[0].embedding_dimension == embeddings.dimension
    assert passages[0].embedding is not None
    assert document_a.id != document_b.id

    conversation = ConversationService(db_session).create_conversation(
        user_a.id,
        ConversationCreate(title="Follow-up"),
    )
    history = MessageService(db_session)
    history.create_message(
        user_a.id,
        conversation.id,
        MessageCreate(role="user", content="Please remember the observatory note."),
    )
    history.create_message(
        user_a.id,
        conversation.id,
        MessageCreate(role="assistant", content="I will use that conversation context."),
    )
    llm = RecordingLLM()
    request_id = uuid4()
    assistant_service = AssistantService(
        db_session,
        embeddings=embeddings,
        llm=llm,
    )
    user_message, assistant_message = assistant_service.respond(
        user_a.id,
        conversation.id,
        "What is the ORCHID calibration code?",
        request_id=request_id,
    )

    assert user_message.role == "user"
    assert assistant_message.content.endswith("[S1].")
    assert assistant_message.sources[0]["document_id"] == str(document_a.id)
    assert any(
        "[S1]" in message["content"] and "ORCHID-47" in message["content"]
        for message in llm.messages
    )
    assert any("Please remember the observatory note." in message["content"] for message in llm.messages)
    retry_user_message, retry_assistant_message = assistant_service.respond(
        user_a.id,
        conversation.id,
        "What is the ORCHID calibration code?",
        request_id=request_id,
    )
    assert retry_user_message.id == user_message.id
    assert retry_assistant_message.id == assistant_message.id

    # The same query scoped to user B only sees user B's copy, never user A's document.
    assistant_b_conversation = ConversationService(db_session).create_conversation(
        user_b.id,
        ConversationCreate(),
    )
    _, assistant_b = AssistantService(
        db_session,
        embeddings=embeddings,
        llm=RecordingLLM(),
    ).respond(
        user_b.id,
        assistant_b_conversation.id,
        "What is the ORCHID calibration code?",
        request_id=uuid4(),
    )
    assert assistant_b.sources[0]["document_id"] == str(document_b.id)
    assert assistant_b.sources[0]["document_id"] != str(document_a.id)


def test_pdf_upload_deduplicates_by_user_and_preserves_chunk_sources(
    client: TestClient,
    db_session: Session,
) -> None:
    users = UserService(db_session)
    user_a = users.create_user(UserCreate(display_name="Uploader A"))
    user_b = users.create_user(UserCreate(display_name="Uploader B"))
    embeddings = KeywordEmbeddingService()
    app.dependency_overrides[get_document_service] = lambda: DocumentService(
        db_session,
        embedding_service=embeddings,
    )
    pdf_bytes = make_pdf_bytes(
        [
            "The same unique passage appears on both pages.",
            "The same unique passage appears on both pages.",
        ]
    )
    upload_url = "/documents/upload"

    try:
        first = client.post(
            upload_url,
            data={"user_id": str(user_a.id)},
            files={"file": ("duplicate.pdf", pdf_bytes, "application/pdf")},
        )
        assert first.status_code == 201
        first_result = first.json()
        document_id = first_result["document"]["id"]
        expected_hash = hashlib.sha256(pdf_bytes).hexdigest()
        assert first_result["duplicate"] is False
        assert first_result["document"]["content_hash"] == expected_hash
        assert first_result["document"]["processing_status"] == "completed"
        assert first_result["document"]["chunk_count"] == 1
        assert first_result["document"]["embedding_count"] == 1
        assert first_result["passage_count"] == 1
        assert first_result["passages"][0]["chunk_hash"]
        assert first_result["passages"][0]["passage_metadata"][
            "duplicate_occurrences"
        ][0]["page_number"] == 2
        first_embedding_calls = embeddings.calls

        retried_completed = DocumentService(
            db_session,
            embedding_service=embeddings,
        ).retry_processing(user_a.id, UUID(document_id))
        assert retried_completed.processing_status == "completed"
        assert embeddings.calls == first_embedding_calls

        physical_document_count = (
            db_session.query(Document).filter_by(user_id=user_a.id).count()
        )
        physical_passage_count = db_session.query(Passage).filter_by(
            document_id=UUID(document_id)
        ).count()

        second = client.post(
            upload_url,
            data={"user_id": str(user_a.id)},
            files={"file": ("duplicate-renamed.pdf", pdf_bytes, "application/pdf")},
        )
        assert second.status_code == 200
        second_result = second.json()
        assert second_result["duplicate"] is True
        assert second_result["document"]["id"] == document_id
        assert second_result["document"]["processing_status"] == "completed"
        assert embeddings.calls == first_embedding_calls
        assert (
            db_session.query(Document).filter_by(user_id=user_a.id).count()
            == physical_document_count
        )
        assert (
            db_session.query(Passage)
            .filter_by(document_id=UUID(second_result["document"]["id"]))
            .count()
            == physical_passage_count
        )
        assert second_result["document"]["embedding_count"] == 1

        document = db_session.get(Document, UUID(document_id))
        assert document is not None
        document.processing_status = "embedding"
        document.processing_started_at = datetime.now(UTC)
        db_session.commit()
        in_progress_duplicate = client.post(
            upload_url,
            data={"user_id": str(user_a.id)},
            files={"file": ("duplicate.pdf", pdf_bytes, "application/pdf")},
        )
        assert in_progress_duplicate.status_code == 200
        assert in_progress_duplicate.json()["duplicate"] is True
        assert in_progress_duplicate.json()["document"]["processing_status"] == "embedding"
        assert embeddings.calls == first_embedding_calls
        document.processing_status = "completed"
        db_session.commit()

        other_user_upload = client.post(
            upload_url,
            data={"user_id": str(user_b.id)},
            files={"file": ("duplicate.pdf", pdf_bytes, "application/pdf")},
        )
        assert other_user_upload.status_code == 201
        other_user_result = other_user_upload.json()
        assert other_user_result["duplicate"] is False
        assert other_user_result["document"]["id"] != document_id
        assert client.get(
            f"/documents/{document_id}?user_id={user_b.id}"
        ).status_code == 404

        first_text = client.post(
            upload_url,
            data={"user_id": str(user_a.id)},
            files={
                "file": (
                    "first.txt",
                    b"Shared text in two independent source files.",
                    "text/plain",
                )
            },
        )
        second_text = client.post(
            upload_url,
            data={"user_id": str(user_a.id)},
            files={
                "file": (
                    "second.txt",
                    b"  Shared text in two independent source files.  \n",
                    "text/plain",
                )
            },
        )
        assert first_text.status_code == second_text.status_code == 201
        first_text_doc = first_text.json()["document"]
        second_text_doc = second_text.json()["document"]
        assert first_text_doc["id"] != second_text_doc["id"]
        first_passage = PassageRepository(db_session).list_by_document(
            UUID(first_text_doc["id"]),
            limit=10,
        )[0]
        second_passage = PassageRepository(db_session).list_by_document(
            UUID(second_text_doc["id"]),
            limit=10,
        )[0]
        assert first_passage.chunk_hash == second_passage.chunk_hash
        retrieved = RetrievalService(
            PassageRepository(db_session),
            embeddings=embeddings,
        ).retrieve(user_a.id, "shared text")
        retrieved_document_ids = {str(item.document.id) for item in retrieved}
        assert first_text_doc["id"] in retrieved_document_ids
        assert second_text_doc["id"] in retrieved_document_ids
    finally:
        app.dependency_overrides.pop(get_document_service, None)


def test_unavailable_local_embeddings_mark_document_failed_and_retry_is_idempotent(
    db_session: Session,
) -> None:
    user = UserService(db_session).create_user(UserCreate())
    request = TextDocumentIngestRequest(
        user_id=user.id,
        title="Needs embeddings",
        text="This note must not be searchable until real embeddings exist.",
    )
    failed, passages, was_duplicate = DocumentService(
        db_session,
        embedding_service=UnavailableEmbeddingService(),
    ).ingest_text(request)
    assert failed.processing_status == "failed"
    assert was_duplicate is False
    assert failed.embedding_count == 0
    assert passages
    assert "local Ollama" in failed.processing_error

    embeddings = KeywordEmbeddingService()
    retrier = DocumentService(db_session, embedding_service=embeddings)
    duplicate, duplicate_passages, was_duplicate = retrier.ingest_text(request)
    assert was_duplicate is True
    assert duplicate.id == failed.id
    assert duplicate.processing_status == "failed"
    assert len(duplicate_passages) == len(passages)
    assert embeddings.calls == 0

    completed = retrier.retry_processing(user.id, failed.id)
    assert completed.processing_status == "completed"
    assert completed.embedding_count == completed.chunk_count
    stored_passages = retrier.passages.list_by_document(failed.id, limit=100)
    calls_after_retry = embeddings.calls

    duplicate_after_retry, duplicate_passages, was_duplicate = retrier.ingest_text(request)
    assert was_duplicate is True
    assert duplicate_after_retry.id == failed.id
    assert duplicate_after_retry.processing_status == "completed"
    assert len(duplicate_passages) == len(stored_passages)
    assert embeddings.calls == calls_after_retry
    assert DocumentRepository(db_session).count_by_user(user.id) == 1


def test_retry_reembeds_passages_when_embedding_model_changes(
    db_session: Session,
) -> None:
    user = UserService(db_session).create_user(UserCreate())
    request = TextDocumentIngestRequest(
        user_id=user.id,
        title="Model migration",
        text="This passage must be embedded in the current local model space.",
    )
    old_embeddings = KeywordEmbeddingService("old-local-model")
    document, passages, duplicate = DocumentService(
        db_session,
        embedding_service=old_embeddings,
    ).ingest_text(request)
    old_vector = passages[0].embedding
    assert duplicate is False
    assert document.embedding_model == "old-local-model"

    new_embeddings = KeywordEmbeddingService("new-local-model")
    assert RetrievalService(
        PassageRepository(db_session),
        embeddings=new_embeddings,
    ).retrieve(user.id, "local model space") == []
    calls_before_retry = new_embeddings.calls
    reprocessed = DocumentService(
        db_session,
        embedding_service=new_embeddings,
    ).retry_processing(user.id, document.id)
    updated_passage = PassageRepository(db_session).list_by_document(
        document.id,
        limit=10,
    )[0]
    assert reprocessed.processing_status == "completed"
    assert reprocessed.embedding_model == "new-local-model"
    assert updated_passage.embedding_model == "new-local-model"
    assert new_embeddings.calls == calls_before_retry + 1
    assert updated_passage.embedding == old_vector
    assert RetrievalService(
        PassageRepository(db_session),
        embeddings=new_embeddings,
    ).retrieve(user.id, "local model space")[0].document.id == document.id


def test_chat_endpoint_persists_user_message_when_local_runtime_is_unavailable(
    client: TestClient,
    db_session: Session,
) -> None:
    app.dependency_overrides[get_assistant_service] = lambda: AssistantService(
        db_session,
        embeddings=UnavailableEmbeddingService(),
    )
    user_id = client.post("/users", json={}).json()["id"]
    conversation_id = client.post(
        f"/users/{user_id}/conversations",
        json={"title": "No provider"},
    ).json()["id"]
    request_id = str(uuid4())
    url = f"/users/{user_id}/conversations/{conversation_id}/messages/responses"
    payload = {"content": "Please answer this.", "request_id": request_id}

    first = client.post(url, json=payload)
    second = client.post(url, json=payload)
    assert first.status_code == second.status_code == 503
    assert "local Ollama" in first.json()["detail"]
    history = client.get(
        f"/users/{user_id}/conversations/{conversation_id}/messages"
    )
    assert history.status_code == 200
    assert history.json()["total"] == 1
    assert history.json()["items"][0]["content"] == payload["content"]


def test_chat_endpoint_returns_and_reuses_persisted_source_response(
    client: TestClient,
    db_session: Session,
) -> None:
    user_id = client.post("/users", json={}).json()["id"]
    embeddings = KeywordEmbeddingService()
    document, _, duplicate = DocumentService(
        db_session,
        embedding_service=embeddings,
    ).ingest_text(
        TextDocumentIngestRequest(
            user_id=user_id,
            title="Calibration record",
            text="The telescope calibration code is ORCHID-47.",
        )
    )
    assert duplicate is False
    assert document.processing_status == "completed"
    llm = RecordingLLM()
    app.dependency_overrides[get_assistant_service] = lambda: AssistantService(
        db_session,
        embeddings=embeddings,
        llm=llm,
    )
    conversation_id = client.post(
        f"/users/{user_id}/conversations",
        json={},
    ).json()["id"]
    request_id = str(uuid4())
    url = f"/users/{user_id}/conversations/{conversation_id}/messages/responses"
    payload = {
        "content": "What is the ORCHID calibration code?",
        "request_id": request_id,
    }

    first = client.post(url, json=payload)
    second = client.post(url, json=payload)
    assert first.status_code == second.status_code == 200
    result = first.json()
    assert result["user_message"]["role"] == "user"
    assert result["assistant_message"]["sources"][0]["document_id"] == str(document.id)
    assert result["assistant_message"]["id"] == second.json()["assistant_message"]["id"]
    history = client.get(
        f"/users/{user_id}/conversations/{conversation_id}/messages"
    ).json()
    assert history["total"] == 2
