from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from memory_ai.db.models.memory_source import MemorySource
from memory_ai.db.repositories.base import BaseRepository


class MemorySourceRepository(BaseRepository[MemorySource]):
    """Database operations for ``MemorySource`` provenance records."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, MemorySource)

    def create(
        self,
        *,
        memory_id: UUID,
        source_type: str,
        message_id: UUID | None = None,
        source_reference: str | None = None,
        excerpt: str | None = None,
        source_metadata: dict[str, Any] | None = None,
        created_at: datetime | None = None,
    ) -> MemorySource:
        source = MemorySource(
            memory_id=memory_id,
            message_id=message_id,
            source_type=source_type,
            source_reference=source_reference,
            excerpt=excerpt,
            source_metadata=source_metadata,
            created_at=created_at if created_at is not None else datetime.now(UTC),
        )
        return self._save(source)

    def list_by_memory(
        self,
        memory_id: UUID,
        *,
        limit: int = 100,
        offset: int = 0,
    ) -> list[MemorySource]:
        stmt = (
            select(MemorySource)
            .where(MemorySource.memory_id == memory_id)
            .order_by(MemorySource.created_at.asc(), MemorySource.id.asc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt))

    def list_by_message(
        self,
        message_id: UUID,
        *,
        limit: int = 100,
        offset: int = 0,
    ) -> list[MemorySource]:
        stmt = (
            select(MemorySource)
            .where(MemorySource.message_id == message_id)
            .order_by(MemorySource.created_at.asc(), MemorySource.id.asc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt))
