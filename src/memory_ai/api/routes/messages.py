"""Message endpoints.

Note: This is an initial development API without authentication. The ``user_id``
path parameter scopes database ownership checks only and does not authenticate callers.
"""
from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from memory_ai.db.session import get_db
from memory_ai.schemas.message import (
    ChatRequest,
    ChatResponse,
    MessageCreate,
    MessageListResponse,
    MessageRead,
)
from memory_ai.services.assistant_service import AssistantService
from memory_ai.services.message_service import MessageService

router = APIRouter(
    prefix="/users/{user_id}/conversations/{conversation_id}/messages",
    tags=["Messages"],
)


def get_message_service(db: Annotated[Session, Depends(get_db)]) -> MessageService:
    return MessageService(db)


def get_assistant_service(
    db: Annotated[Session, Depends(get_db)],
) -> AssistantService:
    return AssistantService(db)


@router.post("", response_model=MessageRead, status_code=status.HTTP_201_CREATED)
def create_message(
    user_id: UUID,
    conversation_id: UUID,
    payload: MessageCreate,
    service: Annotated[MessageService, Depends(get_message_service)],
) -> MessageRead:
    message = service.create_message(user_id, conversation_id, payload)
    return MessageRead.model_validate(message)


@router.post("/responses", response_model=ChatResponse)
def create_assistant_response(
    user_id: UUID,
    conversation_id: UUID,
    payload: ChatRequest,
    service: Annotated[AssistantService, Depends(get_assistant_service)],
) -> ChatResponse:
    user_message, assistant_message = service.respond(
        user_id,
        conversation_id,
        payload.content,
        request_id=payload.request_id,
    )
    return ChatResponse(
        user_message=MessageRead.model_validate(user_message),
        assistant_message=MessageRead.model_validate(assistant_message),
    )


@router.get("", response_model=MessageListResponse)
def list_messages(
    user_id: UUID,
    conversation_id: UUID,
    service: Annotated[MessageService, Depends(get_message_service)],
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
    order: Annotated[Literal["asc", "desc"], Query()] = "asc",
) -> MessageListResponse:
    items, total = service.list_messages(
        user_id,
        conversation_id,
        limit=limit,
        offset=offset,
        ascending=(order == "asc"),
    )
    return MessageListResponse(
        items=[MessageRead.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )
