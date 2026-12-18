from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from uuid import UUID

from sqlalchemy.orm import Session

from memory_ai.db.models.conversation import Conversation
from memory_ai.db.models.user import User
from memory_ai.db.repositories import ConversationRepository, UserRepository
from memory_ai.services.exceptions import NotFoundError


class BaseService:
    """Shared transaction and ownership-check primitives for services."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.conversations = ConversationRepository(db)

    @contextmanager
    def _transaction(self) -> Generator[None, None, None]:
        try:
            yield
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def _require_user(self, user_id: UUID) -> User:
        user = self.users.get_by_id(user_id)
        if user is None:
            raise NotFoundError(f"User {user_id} not found.")
        return user

    def _require_owned_conversation(
        self,
        user_id: UUID,
        conversation_id: UUID,
    ) -> Conversation:
        self._require_user(user_id)
        conversation = self.conversations.get_by_id_for_user(conversation_id, user_id)
        if conversation is None:
            raise NotFoundError(
                f"Conversation {conversation_id} not found for user {user_id}."
            )
        return conversation
