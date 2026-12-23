from __future__ import annotations

from typing import Protocol, TypeVar
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import InstrumentedAttribute, Session

from memory_ai.db.base import Base
from memory_ai.db.repositories.base import BaseRepository


class _ExtractionChildModel(Protocol):
    id: InstrumentedAttribute[UUID]
    run_id: InstrumentedAttribute[UUID]
    user_id: InstrumentedAttribute[UUID]
    document_id: InstrumentedAttribute[UUID]
    extracted_at: InstrumentedAttribute[object]


ExtractionModelT = TypeVar("ExtractionModelT", bound=Base)


class BaseExtractionChildRepository(BaseRepository[ExtractionModelT]):
    """Shared run- and document-scoped queries for semantic extraction records."""

    def __init__(self, db: Session, model: type[ExtractionModelT]) -> None:
        super().__init__(db, model)

    def create_many(self, items: list[ExtractionModelT]) -> list[ExtractionModelT]:
        if not items:
            return []
        self.db.add_all(items)
        self.db.flush()
        for item in items:
            self.db.refresh(item)
        return items

    def list_by_run(
        self,
        run_id: UUID,
        *,
        limit: int = 200,
        offset: int = 0,
    ) -> list[ExtractionModelT]:
        model: _ExtractionChildModel = self.model  # type: ignore[assignment]
        stmt = (
            select(self.model)
            .where(model.run_id == run_id)
            .order_by(model.extracted_at.asc(), model.id.asc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt))

    def list_by_document(
        self,
        document_id: UUID,
        user_id: UUID,
        *,
        limit: int = 200,
        offset: int = 0,
    ) -> list[ExtractionModelT]:
        model: _ExtractionChildModel = self.model  # type: ignore[assignment]
        stmt = (
            select(self.model)
            .where(model.document_id == document_id, model.user_id == user_id)
            .order_by(model.extracted_at.asc(), model.id.asc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt))

    def count_by_run(self, run_id: UUID) -> int:
        model: _ExtractionChildModel = self.model  # type: ignore[assignment]
        stmt = (
            select(func.count())
            .select_from(self.model)
            .where(model.run_id == run_id)
        )
        return int(self.db.scalar(stmt) or 0)

    def delete_by_run(self, run_id: UUID) -> int:
        model: _ExtractionChildModel = self.model  # type: ignore[assignment]
        result = self.db.execute(
            delete(self.model).where(model.run_id == run_id)
        )
        self.db.flush()
        return int(result.rowcount or 0)
