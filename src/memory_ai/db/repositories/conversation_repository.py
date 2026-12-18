from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from memory_ai.db.models.conversation import Conversation
from memory_ai.db.repositories.base import BaseRepository


class ConversationRepository(BaseRepository[Conversation]):
    """Database operations for ``Conversation`` records."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, Conversation)

    def create(
        self,
        *,
        user_id: UUID,
        title: str | None = None,
        created_at: datetime | None = None,
    ) -> Conversation:
        now = created_at if created_at is not None else datetime.now(UTC)
        conversation = Conversation(
            user_id=user_id,
            title=title,
            created_at=now,
            updated_at=now,
        )
        return self._save(conversation)

    def get_by_id_for_user(
        self,
        conversation_id: UUID,
        user_id: UUID,
    ) -> Conversation | None:
        stmt = select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id,
        )
        return self.db.scalar(stmt)

    def list_by_user(
        self,
        user_id: UUID,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Conversation]:
        stmt = (
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(
                Conversation.updated_at.desc(),
                Conversation.created_at.desc(),
                Conversation.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt))

    def count_by_user(self, user_id: UUID) -> int:
        stmt = (
            select(func.count())
            .select_from(Conversation)
            .where(Conversation.user_id == user_id)
        )
        return int(self.db.scalar(stmt) or 0)

    def update_title(
        self,
        conversation: Conversation,
        title: str | None,
    ) -> Conversation:
        conversation.title = title
        conversation.updated_at = datetime.now(UTC)
        return self._save(conversation)

    def touch(self, conversation: Conversation) -> Conversation:
        conversation.updated_at = datetime.now(UTC)
        return self._save(conversation)
