from __future__ import annotations

import uuid
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from memory_ai.core.config import settings
from memory_ai.db.models.document import Document
from memory_ai.db.models.passage import Passage, build_passage_id
from memory_ai.db.repositories import DocumentRepository, PassageRepository
from memory_ai.ingestion import (
    LoadedDocument,
    chunk_document,
    load_plain_text,
    load_uploaded_bytes,
    normalize_document,
    parse_document,
    validate_chunk_config,
)
from memory_ai.schemas.document import TextDocumentIngestRequest
from memory_ai.services.base import BaseService
from memory_ai.services.exceptions import NotFoundError


class DocumentService(BaseService):
    """Coordinates document ingestion, normalization, chunking, and persistence."""

    def __init__(self, db: Session) -> None:
        super().__init__(db)
        self.documents = DocumentRepository(db)
        self.passages = PassageRepository(db)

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

    def _require_owned_document(self, user_id: UUID, document_id: UUID) -> Document:
        self._require_user(user_id)
        document = self.documents.get_by_id_for_user(document_id, user_id)
        if document is None:
            raise NotFoundError(
                f"Document {document_id} not found for user {user_id}."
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
    ) -> tuple[Document, list[Passage]]:
        self._require_user(user_id)

        parsed = parse_document(loaded)
        normalized = normalize_document(parsed)
        chunked = chunk_document(
            normalized,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

        document_id = uuid.uuid4()
        source_metadata: dict[str, Any] = {
            **normalized.metadata,
            "chunk_size": chunk_size,
            "chunk_overlap": chunk_overlap,
            "passage_count": len(chunked),
        }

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
            )

            passage_models = [
                Passage(
                    id=build_passage_id(document.id, item.chunk_index),
                    document_id=document.id,
                    chunk_index=item.chunk_index,
                    page_number=item.page_number,
                    filename=item.filename,
                    text=item.text,
                    char_count=item.char_count,
                    passage_metadata=item.metadata,
                )
                for item in chunked
            ]
            persisted_passages = self.passages.create_many(passage_models)

        return document, persisted_passages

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
    ) -> tuple[Document, list[Passage]]:
        resolved_size, resolved_overlap = self._resolve_chunk_params(
            chunk_size,
            chunk_overlap,
        )
        loaded = load_uploaded_bytes(
            data,
            filename=filename,
            mime_type=mime_type,
            max_size_bytes=settings.MAX_UPLOAD_SIZE_BYTES,
            metadata=metadata,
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
    ) -> tuple[Document, list[Passage]]:
        resolved_size, resolved_overlap = self._resolve_chunk_params(
            payload.chunk_size,
            payload.chunk_overlap,
        )
        loaded = load_plain_text(
            payload.text,
            filename=payload.filename,
            max_size_bytes=settings.MAX_UPLOAD_SIZE_BYTES,
            metadata=payload.source_metadata,
        )
        return self._ingest_loaded(
            user_id=payload.user_id,
            loaded=loaded,
            title=payload.title,
            chunk_size=resolved_size,
            chunk_overlap=resolved_overlap,
        )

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
