from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

MessageRole = Literal["system", "user", "assistant", "tool"]


class MessageCreate(BaseModel):
    role: MessageRole
    content: str = Field(min_length=1)

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message content must not be empty.")
        return value


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    role: MessageRole
    content: str
    sources: list[dict[str, Any]] | None = None
    created_at: datetime


class MessageListResponse(BaseModel):
    items: list[MessageRead]
    total: int
    limit: int
    offset: int


class ChatRequest(BaseModel):
    content: str = Field(min_length=1)
    request_id: UUID | None = None

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message content must not be empty.")
        return value


class ChatResponse(BaseModel):
    user_message: MessageRead
    assistant_message: MessageRead
