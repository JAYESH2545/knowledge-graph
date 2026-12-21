from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from memory_ai.db.models.message import Message
from memory_ai.db.repositories import MessageRepository
from memory_ai.schemas.message import MessageCreate
from memory_ai.services.base import BaseService


class MessageService(BaseService):
    """Business operations for messages within user-owned conversations."""

    def __init__(self, db: Session) -> None:
        super().__init__(db)
        self.messages = MessageRepository(db)

    def create_message(
        self,
        user_id: UUID,
        conversation_id: UUID,
        payload: MessageCreate,
        *,
        request_id: UUID | None = None,
    ) -> Message:
        conversation = self._require_owned_conversation(user_id, conversation_id)
        with self._transaction():
            message = self.messages.create(
                conversation_id=conversation.id,
                role=payload.role,
                content=payload.content,
                request_id=request_id,
            )
            self.conversations.touch(conversation)
        return message

    def list_messages(
        self,
        user_id: UUID,
        conversation_id: UUID,
        *,
        limit: int = 100,
        offset: int = 0,
        ascending: bool = True,
    ) -> tuple[list[Message], int]:
        self._require_owned_conversation(user_id, conversation_id)
        items = self.messages.list_by_conversation(
            conversation_id,
            limit=limit,
            offset=offset,
            ascending=ascending,
        )
        total = self.messages.count_by_conversation(conversation_id)
        return items, total
