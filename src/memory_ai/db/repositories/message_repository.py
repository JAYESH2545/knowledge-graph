from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from memory_ai.db.models.message import Message
from memory_ai.db.repositories.base import BaseRepository


class MessageRepository(BaseRepository[Message]):
    """Database operations for ``Message`` records."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, Message)

    def create(
        self,
        *,
        conversation_id: UUID,
        role: str,
        content: str,
        sources: list[dict[str, object]] | None = None,
        request_id: UUID | None = None,
        created_at: datetime | None = None,
    ) -> Message:
        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            sources=sources,
            request_id=request_id,
            created_at=created_at if created_at is not None else datetime.now(UTC),
        )
        return self._save(message)

    def get_by_request_id(
        self,
        conversation_id: UUID,
        request_id: UUID,
        *,
        role: str | None = None,
    ) -> Message | None:
        stmt = select(Message).where(
            Message.conversation_id == conversation_id,
            Message.request_id == request_id,
        )
        if role is not None:
            stmt = stmt.where(Message.role == role)
        return self.db.scalar(stmt)

    def list_by_conversation(
        self,
        conversation_id: UUID,
        *,
        limit: int = 100,
        offset: int = 0,
        ascending: bool = True,
    ) -> list[Message]:
        order_clauses = (
            (Message.created_at.asc(), Message.id.asc())
            if ascending
            else (Message.created_at.desc(), Message.id.desc())
        )
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(*order_clauses)
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt))

    def list_recent_by_conversation(
        self,
        conversation_id: UUID,
        *,
        limit: int = 20,
    ) -> list[Message]:
        if limit <= 0:
            return []
        recent = self.list_by_conversation(
            conversation_id,
            limit=limit,
            offset=0,
            ascending=False,
        )
        recent.reverse()
        return recent

    def count_by_conversation(self, conversation_id: UUID) -> int:
        stmt = (
            select(func.count())
            .select_from(Message)
            .where(Message.conversation_id == conversation_id)
        )
        return int(self.db.scalar(stmt) or 0)
