from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from memory_ai.db.models.extracted_fact import ExtractedFact
from memory_ai.db.repositories.extraction_base import BaseExtractionChildRepository


class ExtractedFactRepository(BaseExtractionChildRepository[ExtractedFact]):
    """Database operations for ``ExtractedFact`` records."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, ExtractedFact)

    def list_by_user(
        self,
        user_id: UUID,
        *,
        fact_type: str | None = None,
        limit: int = 200,
        offset: int = 0,
    ) -> list[ExtractedFact]:
        stmt = select(ExtractedFact).where(ExtractedFact.user_id == user_id)
        if fact_type is not None:
            stmt = stmt.where(ExtractedFact.fact_type == fact_type)
        stmt = (
            stmt.order_by(
                ExtractedFact.extracted_at.desc(),
                ExtractedFact.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt))
