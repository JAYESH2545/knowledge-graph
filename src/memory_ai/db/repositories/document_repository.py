from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from memory_ai.db.models.document import Document
from memory_ai.db.repositories.base import BaseRepository


class DocumentRepository(BaseRepository[Document]):
    """Database operations for ``Document`` source records."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, Document)

    def create(
        self,
        *,
        user_id: UUID,
        source_type: str,
        filename: str | None,
        mime_type: str | None,
        file_size_bytes: int,
        content_hash: str,
        title: str | None = None,
        source_metadata: dict[str, Any] | None = None,
        document_id: UUID | None = None,
        raw_content: bytes | None = None,
    ) -> Document:
        document = Document(
            id=document_id,
            user_id=user_id,
            source_type=source_type,
            filename=filename,
            mime_type=mime_type,
            file_size_bytes=file_size_bytes,
            content_hash=content_hash,
            title=title,
            source_metadata=source_metadata,
            raw_content=raw_content,
        )
        return self._save(document)

    def get_by_id_for_user(
        self,
        document_id: UUID,
        user_id: UUID,
        *,
        for_update: bool = False,
    ) -> Document | None:
        stmt = select(Document).where(
            Document.id == document_id,
            Document.user_id == user_id,
        )
        if for_update:
            stmt = stmt.with_for_update()
        return self.db.scalar(stmt)

    def get_by_hash_for_user(
        self,
        content_hash: str,
        user_id: UUID,
    ) -> Document | None:
        stmt = (
            select(Document)
            .where(
                Document.content_hash == content_hash,
                Document.user_id == user_id,
                Document.duplicate_of_id.is_(None),
            )
            .order_by(Document.created_at.asc(), Document.id.asc())
            .limit(1)
        )
        return self.db.scalar(stmt)

    def _filter_user_documents(
        self,
        stmt: Select[Any],
        *,
        user_id: UUID,
        source_type: str | None = None,
    ) -> Select[Any]:
        stmt = stmt.where(
            Document.user_id == user_id,
            Document.duplicate_of_id.is_(None),
        )
        if source_type is not None:
            stmt = stmt.where(Document.source_type == source_type)
        return stmt

    def list_by_user(
        self,
        user_id: UUID,
        *,
        source_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Document]:
        stmt = self._filter_user_documents(
            select(Document),
            user_id=user_id,
            source_type=source_type,
        )
        stmt = (
            stmt.order_by(Document.created_at.desc(), Document.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt))

    def count_by_user(
        self,
        user_id: UUID,
        *,
        source_type: str | None = None,
    ) -> int:
        stmt = self._filter_user_documents(
            select(func.count()).select_from(Document),
            user_id=user_id,
            source_type=source_type,
        )
        return int(self.db.scalar(stmt) or 0)
