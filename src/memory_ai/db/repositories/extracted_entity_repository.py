from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from memory_ai.db.models.extracted_entity import ExtractedEntity
from memory_ai.db.repositories.extraction_base import BaseExtractionChildRepository


class ExtractedEntityRepository(BaseExtractionChildRepository[ExtractedEntity]):
    """Database operations for ``ExtractedEntity`` records."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, ExtractedEntity)

    def list_by_user(
        self,
        user_id: UUID,
        *,
        entity_type: str | None = None,
        limit: int = 200,
        offset: int = 0,
    ) -> list[ExtractedEntity]:
        stmt = select(ExtractedEntity).where(ExtractedEntity.user_id == user_id)
        if entity_type is not None:
            stmt = stmt.where(ExtractedEntity.entity_type == entity_type)
        stmt = (
            stmt.order_by(
                ExtractedEntity.extracted_at.desc(),
                ExtractedEntity.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt))
