"""Conversation endpoints.

Note: This is an initial development API without authentication. The ``user_id``
path parameter scopes database ownership checks only and does not authenticate callers.
"""
from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from memory_ai.db.session import get_db
from memory_ai.schemas.conversation import (
    ConversationCreate,
    ConversationListResponse,
    ConversationRead,
    ConversationUpdate,
)
from memory_ai.services.conversation_service import ConversationService

router = APIRouter(prefix="/users/{user_id}/conversations", tags=["Conversations"])


def get_conversation_service(
    db: Annotated[Session, Depends(get_db)],
) -> ConversationService:
    return ConversationService(db)


@router.post("", response_model=ConversationRead, status_code=status.HTTP_201_CREATED)
def create_conversation(
    user_id: UUID,
    payload: ConversationCreate,
    service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> ConversationRead:
    conversation = service.create_conversation(user_id, payload)
    return ConversationRead.model_validate(conversation)


@router.get("", response_model=ConversationListResponse)
def list_conversations(
    user_id: UUID,
    service: Annotated[ConversationService, Depends(get_conversation_service)],
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ConversationListResponse:
    items, total = service.list_conversations(user_id, limit=limit, offset=offset)
    return ConversationListResponse(
        items=[ConversationRead.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{conversation_id}", response_model=ConversationRead)
def get_conversation(
    user_id: UUID,
    conversation_id: UUID,
    service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> ConversationRead:
    conversation = service.get_conversation(user_id, conversation_id)
    return ConversationRead.model_validate(conversation)


@router.patch("/{conversation_id}", response_model=ConversationRead)
def update_conversation(
    user_id: UUID,
    conversation_id: UUID,
    payload: ConversationUpdate,
    service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> ConversationRead:
    conversation = service.update_conversation(user_id, conversation_id, payload)
    return ConversationRead.model_validate(conversation)


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    user_id: UUID,
    conversation_id: UUID,
    service: Annotated[ConversationService, Depends(get_conversation_service)],
) -> Response:
    service.delete_conversation(user_id, conversation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
