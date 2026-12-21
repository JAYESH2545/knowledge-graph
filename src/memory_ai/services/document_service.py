from __future__ import annotations

import hashlib
import logging
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from memory_ai.core.ai_errors import AIConfigurationError, AIProviderError
from memory_ai.core.config import settings
from memory_ai.db.models.document import Document
from memory_ai.db.models.passage import Passage
from memory_ai.db.repositories import DocumentRepository, PassageRepository
from memory_ai.embeddings.service import EmbeddingService
from memory_ai.ingestion import (
    LoadedDocument,
    chunk_document,
    load_plain_text,
    load_uploaded_bytes,
    normalize_document,
    parse_document,
    validate_chunk_config,
)
from memory_ai.ingestion.exceptions import EmptyDocumentError, IngestionError
from memory_ai.ingestion.loaders.document_loader import (
    DEFAULT_MIME_TYPES,
    EXTENSION_SOURCE_TYPES,
    sanitize_filename,
)
from memory_ai.schemas.document import TextDocumentIngestRequest
from memory_ai.services.base import BaseService
from memory_ai.services.exceptions import NotFoundError

logger = logging.getLogger(__name__)
_PROCESSING_STATES = {"uploaded", "extracting", "chunking", "embedding", "indexing"}
_STALE_PROCESSING_AFTER = timedelta(minutes=30)


class DocumentService(BaseService):
    """Coordinates document ingestion, embedding, indexing, and persistence."""

    def __init__(
        self,
        db: Session,
        *,
        embedding_service: EmbeddingService | None = None,
    ) -> None:
        super().__init__(db)
        self.documents = DocumentRepository(db)
        self.passages = PassageRepository(db)
        self.embedding_service = embedding_service

    def _resolve_chunk_params(
        self,
        chunk_size: int | None,
        chunk_overlap: int | None,
    ) -> tuple[int, int]:
        resolved_size = (
            chunk_size if chunk_size is not None else settings.DEFAULT_CHUNK_SIZE
        )
        resolved_overlap = (
            chunk_overlap
            if chunk_overlap is not None
            else settings.DEFAULT_CHUNK_OVERLAP
        )
        validate_chunk_config(resolved_size, resolved_overlap)
        return resolved_size, resolved_overlap

    def _require_owned_document(
        self,
        user_id: UUID,
        document_id: UUID,
        *,
        for_update: bool = False,
    ) -> Document:
        self._require_user(user_id)
        document = self.documents.get_by_id_for_user(
            document_id,
            user_id,
            for_update=for_update,
        )
        if document is None:
            raise NotFoundError(
                f"Document {document_id} not found for user {user_id}."
            )
        return document

    def _store_document(
        self,
        *,
        user_id: UUID,
        loaded: LoadedDocument,
        title: str | None,
        chunk_size: int,
        chunk_overlap: int,
    ) -> tuple[Document, bool]:
        self._require_user(user_id)
        existing = self.documents.get_by_hash_for_user(loaded.content_hash, user_id)
        if existing is not None:
            return existing, True

        source_metadata: dict[str, Any] = {
            **loaded.metadata,
            "chunk_size": chunk_size,
            "chunk_overlap": chunk_overlap,
        }
        document_id = uuid.uuid4()
        try:
            with self._transaction():
                document = self.documents.create(
                    document_id=document_id,
                    user_id=user_id,
                    source_type=loaded.source_type,
                    filename=loaded.filename,
                    mime_type=loaded.mime_type,
                    file_size_bytes=loaded.size_bytes,
                    content_hash=loaded.content_hash,
                    title=title or loaded.filename,
                    source_metadata=source_metadata,
                    raw_content=loaded.raw_bytes,
                )
            return document, False
        except IntegrityError:
            self.db.rollback()
            existing = self.documents.get_by_hash_for_user(
                loaded.content_hash,
                user_id,
            )
            if existing is None:
                raise
            return existing, True

    def _set_processing_state(
        self,
        document: Document,
        state: str,
        *,
        started_at: datetime | None = None,
        completed_at: datetime | None = None,
        error: str | None = None,
        reset_completed_at: bool = False,
    ) -> None:
        document.processing_status = state
        document.processing_error = error
        if state != "completed":
            document.embedding_model = None
            document.embedding_dimension = None
        if started_at is not None:
            document.processing_started_at = started_at
        if completed_at is not None:
            document.processing_completed_at = completed_at
        elif reset_completed_at:
            document.processing_completed_at = None
        with self._transaction():
            self.db.add(document)

    def _get_embedding_service(self) -> EmbeddingService:
        if self.embedding_service is None:
            self.embedding_service = EmbeddingService()
        return self.embedding_service

    def _process(self, document: Document) -> Document:
        now = datetime.now(UTC)
        if document.processing_status == "completed":
            passages = self.passages.list_by_document(document.id, limit=100000)
            embedding_model = (
                self.embedding_service.model
                if self.embedding_service is not None
                else settings.OLLAMA_EMBEDDING_MODEL
            )
            embedding_dimension = (
                self.embedding_service.dimension
                if self.embedding_service is not None
                else settings.OLLAMA_EMBEDDING_DIMENSION
            )
            if (
                document.embedding_count == document.chunk_count
                and document.embedding_model == embedding_model
                and document.embedding_dimension == embedding_dimension
                and all(
                    passage.embedding_model == embedding_model
                    and passage.embedding_dimension == embedding_dimension
                    and passage.embedding is not None
                    and len(passage.embedding) == embedding_dimension
                    for passage in passages
                )
            ):
                return document

        started_at = document.processing_started_at or now
        if (
            document.processing_status in _PROCESSING_STATES - {"uploaded"}
            and document.processing_started_at is not None
            and now - document.processing_started_at < _STALE_PROCESSING_AFTER
        ):
            return document
        if document.processing_status == "failed" or (
            document.processing_started_at is not None
            and now - document.processing_started_at >= _STALE_PROCESSING_AFTER
        ):
            started_at = now
        self._set_processing_state(
            document,
            "extracting",
            started_at=started_at,
            reset_completed_at=True,
        )
        try:
            chunk_size = int(
                (document.source_metadata or {}).get(
                    "chunk_size",
                    settings.DEFAULT_CHUNK_SIZE,
                )
            )
            chunk_overlap = int(
                (document.source_metadata or {}).get(
                    "chunk_overlap",
                    settings.DEFAULT_CHUNK_OVERLAP,
                )
            )
            validate_chunk_config(chunk_size, chunk_overlap)

            if document.raw_content is not None:
                loaded = LoadedDocument(
                    source_type=document.source_type,
                    raw_bytes=document.raw_content,
                    filename=document.filename,
                    mime_type=document.mime_type,
                    size_bytes=document.file_size_bytes,
                    content_hash=document.content_hash,
                    metadata=dict(document.source_metadata or {}),
                )
                parsed = normalize_document(parse_document(loaded))
                extracted_characters = sum(len(segment.text) for segment in parsed.segments)
                document.extracted_characters = extracted_characters
                document.source_metadata = {
                    **(document.source_metadata or {}),
                    **parsed.metadata,
                }
                self._set_processing_state(document, "chunking")
                chunks = chunk_document(
                    parsed,
                    chunk_size=chunk_size,
                    chunk_overlap=chunk_overlap,
                )
                with self._transaction():
                    synchronized = self.passages.synchronize_for_document(
                        document.id,
                        chunks,
                    )
                    document.chunk_count = len(synchronized)
                    document.source_metadata = {
                        **(document.source_metadata or {}),
                        "passage_count": len(synchronized),
                    }
                    self.db.add(document)
            else:
                synchronized = self.passages.list_by_document(document.id, limit=100000)
                if not synchronized:
                    raise EmptyDocumentError(
                        "No stored source text is available to process this document."
                    )
                document.extracted_characters = sum(
                    passage.char_count for passage in synchronized
                )
                document.chunk_count = len(synchronized)
                with self._transaction():
                    self.db.add(document)

            self._set_processing_state(document, "embedding")
            embeddings = self._get_embedding_service()
            document.embedding_count = sum(
                1
                for passage in synchronized
                if passage.embedding_model == embeddings.model
                and passage.embedding_dimension == embeddings.dimension
                and passage.embedding is not None
                and len(passage.embedding) == embeddings.dimension
            )
            pending = [
                passage
                for passage in synchronized
                if not (
                    passage.embedding_model == embeddings.model
                    and passage.embedding_dimension == embeddings.dimension
                    and passage.embedding is not None
                    and len(passage.embedding) == embeddings.dimension
                )
            ]
            for offset in range(0, len(pending), 64):
                batch = pending[offset : offset + 64]
                vectors = embeddings.embed_texts([passage.text for passage in batch])
                with self._transaction():
                    for passage, vector in zip(batch, vectors, strict=True):
                        passage.embedding = vector
                        passage.embedding_model = embeddings.model
                        passage.embedding_dimension = embeddings.dimension
                        self.db.add(passage)
                    document.embedding_count = sum(
                        1
                        for passage in synchronized
                        if passage.embedding_model == embeddings.model
                        and passage.embedding_dimension == embeddings.dimension
                        and passage.embedding is not None
                        and len(passage.embedding) == embeddings.dimension
                    )
                    self.db.add(document)

            self._set_processing_state(document, "indexing")
            if document.embedding_count != document.chunk_count:
                raise RuntimeError(
                    "Indexing stopped because not every passage has a valid embedding."
                )
            self._set_processing_state(
                document,
                "completed",
                completed_at=datetime.now(UTC),
            )
            document.embedding_model = embeddings.model
            document.embedding_dimension = embeddings.dimension
            with self._transaction():
                self.db.add(document)
        except Exception as exc:
            self.db.rollback()
            document = self.documents.get_by_id(document.id) or document
            document.processing_status = "failed"
            if isinstance(exc, (AIConfigurationError, AIProviderError, IngestionError)):
                document.processing_error = str(exc)[:1000]
            else:
                document.processing_error = (
                    "Document processing failed unexpectedly. "
                    "Check backend logs and retry."
                )
            document.embedding_model = None
            document.embedding_dimension = None
            document.processing_completed_at = datetime.now(UTC)
            if document.processing_started_at is None:
                document.processing_started_at = started_at
            with self._transaction():
                self.db.add(document)
            logger.exception(
                "Document processing failed for document %s (user %s)",
                document.id,
                document.user_id,
            )
        return document

    def _ingest_loaded(
        self,
        *,
        user_id: UUID,
        loaded: LoadedDocument,
        title: str | None,
        chunk_size: int,
        chunk_overlap: int,
    ) -> tuple[Document, list[Passage], bool]:
        document, duplicate = self._store_document(
            user_id=user_id,
            loaded=loaded,
            title=title,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        if not duplicate:
            document = self._process(document)
        passages = self.passages.list_by_document(document.id, limit=100000)
        return document, passages, duplicate

    def ingest_upload(
        self,
        *,
        user_id: UUID,
        data: bytes,
        filename: str | None,
        mime_type: str | None = None,
        title: str | None = None,
        metadata: dict[str, Any] | None = None,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> tuple[Document, list[Passage], bool]:
        resolved_size, resolved_overlap = self._resolve_chunk_params(
            chunk_size,
            chunk_overlap,
        )
        try:
            loaded = load_uploaded_bytes(
                data,
                filename=filename,
                mime_type=mime_type,
                max_size_bytes=settings.MAX_UPLOAD_SIZE_BYTES,
                metadata=metadata,
            )
        except EmptyDocumentError:
            clean_name = sanitize_filename(filename)
            extension = Path(clean_name or "").suffix.lower()
            source_type = EXTENSION_SOURCE_TYPES.get(extension)
            if source_type is None:
                raise
            loaded = LoadedDocument(
                source_type=source_type,
                raw_bytes=data,
                filename=clean_name,
                mime_type=mime_type or DEFAULT_MIME_TYPES[source_type],
                size_bytes=len(data),
                content_hash=hashlib.sha256(data).hexdigest(),
                metadata=dict(metadata or {}),
            )
        return self._ingest_loaded(
            user_id=user_id,
            loaded=loaded,
            title=title,
            chunk_size=resolved_size,
            chunk_overlap=resolved_overlap,
        )

    def ingest_text(
        self,
        payload: TextDocumentIngestRequest,
    ) -> tuple[Document, list[Passage], bool]:
        resolved_size, resolved_overlap = self._resolve_chunk_params(
            payload.chunk_size,
            payload.chunk_overlap,
        )
        try:
            loaded = load_plain_text(
                payload.text,
                filename=payload.filename,
                max_size_bytes=settings.MAX_UPLOAD_SIZE_BYTES,
                metadata=payload.source_metadata,
            )
        except EmptyDocumentError:
            raw_bytes = payload.text.encode("utf-8")
            loaded = LoadedDocument(
                source_type="text",
                raw_bytes=raw_bytes,
                filename=payload.filename,
                mime_type="text/plain",
                size_bytes=len(raw_bytes),
                content_hash=hashlib.sha256(raw_bytes).hexdigest(),
                metadata=dict(payload.source_metadata or {}),
            )
        return self._ingest_loaded(
            user_id=payload.user_id,
            loaded=loaded,
            title=payload.title,
            chunk_size=resolved_size,
            chunk_overlap=resolved_overlap,
        )

    def retry_processing(self, user_id: UUID, document_id: UUID) -> Document:
        document = self._require_owned_document(
            user_id,
            document_id,
            for_update=True,
        )
        if document.duplicate_of_id is not None:
            canonical = self.documents.get_by_id_for_user(
                document.duplicate_of_id,
                user_id,
                for_update=True,
            )
            if canonical is not None:
                document = canonical
        return self._process(document)

    def list_documents(
        self,
        user_id: UUID,
        *,
        source_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Document], int]:
        self._require_user(user_id)
        items = self.documents.list_by_user(
            user_id,
            source_type=source_type,
            limit=limit,
            offset=offset,
        )
        total = self.documents.count_by_user(user_id, source_type=source_type)
        return items, total

    def get_document(self, user_id: UUID, document_id: UUID) -> Document:
        return self._require_owned_document(user_id, document_id)

    def list_passages(
        self,
        user_id: UUID,
        document_id: UUID,
        *,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[Passage], int]:
        self._require_owned_document(user_id, document_id)
        items = self.passages.list_by_document(
            document_id,
            limit=limit,
            offset=offset,
        )
        total = self.passages.count_by_document(document_id)
        return items, total
