from __future__ import annotations

import hashlib
import os
import time
from collections.abc import Sequence
from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from memory_ai.core.config import settings
from memory_ai.db.models.message import Message
from memory_ai.db.repositories import PassageRepository
from memory_ai.embeddings.service import EmbeddingService
from memory_ai.llm.service import LLMService
from memory_ai.ollama.client import OllamaClient
from memory_ai.retrieval.service import RetrievalService
from memory_ai.schemas.conversation import ConversationCreate
from memory_ai.schemas.document import DocumentRead
from memory_ai.schemas.user import UserCreate
from memory_ai.services.assistant_service import AssistantService
from memory_ai.services.conversation_service import ConversationService
from memory_ai.services.document_service import DocumentService
from memory_ai.services.user_service import UserService
from tests.unit.test_ingestion_unit import make_pdf_bytes

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_LOCAL_OLLAMA_TESTS") != "1",
    reason="Set RUN_LOCAL_OLLAMA_TESTS=1 to run real local model inference.",
)


class CountingEmbeddingService(EmbeddingService):
    def __init__(self, client: OllamaClient) -> None:
        super().__init__(client)
        self.calls = 0

    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        self.calls += 1
        return super().embed_texts(texts)


def test_live_local_pdf_rag_and_duplicate_workflow(db_session: Session) -> None:
    ollama = OllamaClient()
    installed = ollama.list_models()
    assert settings.OLLAMA_CHAT_MODEL in installed or (
        ":" not in settings.OLLAMA_CHAT_MODEL
        and f"{settings.OLLAMA_CHAT_MODEL}:latest" in installed
    )
    assert settings.OLLAMA_EMBEDDING_MODEL in installed or (
        ":" not in settings.OLLAMA_EMBEDDING_MODEL
        and f"{settings.OLLAMA_EMBEDDING_MODEL}:latest" in installed
    )

    users = UserService(db_session)
    owner = users.create_user(UserCreate(display_name="Local inference test owner"))
    other_user = users.create_user(UserCreate(display_name="Local inference test other"))
    embeddings = CountingEmbeddingService(ollama)
    pdf_bytes = make_pdf_bytes(
        ["The archive retrieval phrase is cobalt lantern 731."]
    )
    service = DocumentService(db_session, embedding_service=embeddings)
    started_at = time.perf_counter()
    document, passages, duplicate = service.ingest_upload(
        user_id=owner.id,
        data=pdf_bytes,
        filename="local-rag-check.pdf",
        mime_type="application/pdf",
    )
    processing_seconds = time.perf_counter() - started_at

    assert duplicate is False
    assert document.processing_status == "completed"
    assert document.content_hash == hashlib.sha256(pdf_bytes).hexdigest()
    assert document.extracted_characters > 0
    assert document.embedding_model == settings.OLLAMA_EMBEDDING_MODEL
    assert document.embedding_dimension == settings.OLLAMA_EMBEDDING_DIMENSION
    assert document.embedding_count == document.chunk_count == len(passages)
    assert document.raw_content == pdf_bytes
    assert processing_seconds > 0
    assert DocumentRead.model_validate(document).searchable is True
    assert all(
        passage.embedding is not None
        and len(passage.embedding) == settings.OLLAMA_EMBEDDING_DIMENSION
        for passage in passages
    )
    first_embedding_calls = embeddings.calls

    duplicate_document, _, was_duplicate = service.ingest_upload(
        user_id=owner.id,
        data=pdf_bytes,
        filename="local-rag-check-copy.pdf",
        mime_type="application/pdf",
    )
    assert was_duplicate is True
    assert duplicate_document.id == document.id
    assert embeddings.calls == first_embedding_calls

    query = "What is the archive retrieval phrase?"
    retrieved = RetrievalService(
        PassageRepository(db_session),
        embeddings=embeddings,
    ).retrieve(owner.id, query)
    assert retrieved
    assert retrieved[0].document.id == document.id
    assert "cobalt lantern 731" in retrieved[0].passage.text.lower()
    assert RetrievalService(
        PassageRepository(db_session),
        embeddings=embeddings,
    ).retrieve(other_user.id, query) == []

    conversation = ConversationService(db_session).create_conversation(
        owner.id,
        ConversationCreate(title="Local PDF answer"),
    )
    request_id = uuid4()
    assistant = AssistantService(
        db_session,
        embeddings=embeddings,
        llm=LLMService(ollama),
    )
    user_message, assistant_message = assistant.respond(
        owner.id,
        conversation.id,
        query,
        request_id=request_id,
    )
    repeated_user_message, repeated_assistant_message = assistant.respond(
        owner.id,
        conversation.id,
        query,
        request_id=request_id,
    )
    assert assistant_message.content
    assert assistant_message.sources
    assert assistant_message.sources[0]["document_id"] == str(document.id)
    assert assistant_message.sources[0]["passage_id"] == str(retrieved[0].passage.id)
    assert assistant_message.sources
    assert assistant_message.sources[0]["document_id"] == str(document.id)
    assert repeated_user_message.id == user_message.id
    assert repeated_assistant_message.id == assistant_message.id
    assert db_session.query(Message).filter_by(conversation_id=conversation.id).count() == 2
