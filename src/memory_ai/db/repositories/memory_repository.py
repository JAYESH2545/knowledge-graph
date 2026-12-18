from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from memory_ai.db.models.memory import Memory
from memory_ai.db.repositories.base import UNSET, BaseRepository, _UnsetType


class MemoryRepository(BaseRepository[Memory]):
    """Database operations for ``Memory`` records."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, Memory)

    def create(
        self,
        *,
        user_id: UUID,
        memory_type: str,
        content: str,
        status: str = "active",
        confidence: float = 0.5,
        valid_from: datetime | None = None,
        valid_until: datetime | None = None,
    ) -> Memory:
        memory = Memory(
            user_id=user_id,
            memory_type=memory_type,
            content=content,
            status=status,
            confidence=confidence,
            valid_from=valid_from,
            valid_until=valid_until,
        )
        return self._save(memory)

    def get_by_id_for_user(
        self,
        memory_id: UUID,
        user_id: UUID,
    ) -> Memory | None:
        stmt = select(Memory).where(
            Memory.id == memory_id,
            Memory.user_id == user_id,
        )
        return self.db.scalar(stmt)

    def _filter_user_memories(
        self,
        stmt: Select[Any],
        *,
        user_id: UUID,
        memory_type: str | None = None,
        status: str | None = None,
        min_confidence: float | None = None,
    ) -> Select[Any]:
        stmt = stmt.where(Memory.user_id == user_id)
        if memory_type is not None:
            stmt = stmt.where(Memory.memory_type == memory_type)
        if status is not None:
            stmt = stmt.where(Memory.status == status)
        if min_confidence is not None:
            stmt = stmt.where(Memory.confidence >= min_confidence)
        return stmt

    def list_by_user(
        self,
        user_id: UUID,
        *,
        memory_type: str | None = None,
        status: str | None = None,
        min_confidence: float | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Memory]:
        stmt = self._filter_user_memories(
            select(Memory),
            user_id=user_id,
            memory_type=memory_type,
            status=status,
            min_confidence=min_confidence,
        )
        stmt = (
            stmt.order_by(
                Memory.created_at.desc(),
                Memory.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt))

    def count_by_user(
        self,
        user_id: UUID,
        *,
        memory_type: str | None = None,
        status: str | None = None,
        min_confidence: float | None = None,
    ) -> int:
        stmt = self._filter_user_memories(
            select(func.count()).select_from(Memory),
            user_id=user_id,
            memory_type=memory_type,
            status=status,
            min_confidence=min_confidence,
        )
        return int(self.db.scalar(stmt) or 0)

    def update(
        self,
        memory: Memory,
        *,
        memory_type: str | _UnsetType = UNSET,
        content: str | _UnsetType = UNSET,
        status: str | _UnsetType = UNSET,
        confidence: float | _UnsetType = UNSET,
        valid_from: datetime | None | _UnsetType = UNSET,
        valid_until: datetime | None | _UnsetType = UNSET,
    ) -> Memory:
        return self._apply_updates(
            memory,
            memory_type=memory_type,
            content=content,
            status=status,
            confidence=confidence,
            valid_from=valid_from,
            valid_until=valid_until,
        )

    def update_status(self, memory: Memory, status: str) -> Memory:
        memory.status = status
        return self._save(memory)
