from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from memory_ai.db.models.conversation import Conversation
from memory_ai.schemas.conversation import ConversationCreate, ConversationUpdate
from memory_ai.services.base import BaseService


class ConversationService(BaseService):
    """Business operations for user-owned conversations."""

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def create_conversation(
        self,
        user_id: UUID,
        payload: ConversationCreate,
    ) -> Conversation:
        self._require_user(user_id)
        with self._transaction():
            conversation = self.conversations.create(
                user_id=user_id,
                title=payload.title,
            )
        return conversation

    def list_conversations(
        self,
        user_id: UUID,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Conversation], int]:
        self._require_user(user_id)
        items = self.conversations.list_by_user(user_id, limit=limit, offset=offset)
        total = self.conversations.count_by_user(user_id)
        return items, total

    def get_conversation(
        self,
        user_id: UUID,
        conversation_id: UUID,
    ) -> Conversation:
        return self._require_owned_conversation(user_id, conversation_id)

    def update_conversation(
        self,
        user_id: UUID,
        conversation_id: UUID,
        payload: ConversationUpdate,
    ) -> Conversation:
        conversation = self._require_owned_conversation(user_id, conversation_id)
        if "title" not in payload.model_fields_set:
            return conversation

        with self._transaction():
            updated = self.conversations.update_title(conversation, payload.title)
        return updated

    def delete_conversation(
        self,
        user_id: UUID,
        conversation_id: UUID,
    ) -> None:
        conversation = self._require_owned_conversation(user_id, conversation_id)
        with self._transaction():
            self.conversations.delete(conversation)
