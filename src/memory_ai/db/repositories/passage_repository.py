from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from memory_ai.db.models.passage import Passage
from memory_ai.db.repositories.base import BaseRepository


class PassageRepository(BaseRepository[Passage]):
    """Database operations for ``Passage`` chunk records."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, Passage)

    def create_many(self, passages: list[Passage]) -> list[Passage]:
        if not passages:
            return []
        self.db.add_all(passages)
        self.db.flush()
        for passage in passages:
            self.db.refresh(passage)
        return passages

    def list_by_document(
        self,
        document_id: UUID,
        *,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Passage]:
        stmt = (
            select(Passage)
            .where(Passage.document_id == document_id)
            .order_by(Passage.chunk_index.asc(), Passage.id.asc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt))

    def count_by_document(self, document_id: UUID) -> int:
        stmt = (
            select(func.count())
            .select_from(Passage)
            .where(Passage.document_id == document_id)
        )
        return int(self.db.scalar(stmt) or 0)
