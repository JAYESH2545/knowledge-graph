"""Document ingestion and passage retrieval endpoints.

Note: This is an initial development API without authentication. The ``user_id``
parameter scopes database ownership checks only and does not authenticate callers.
"""
from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.orm import Session

from memory_ai.core.config import settings
from memory_ai.db.session import get_db
from memory_ai.schemas.document import (
    DocumentIngestResponse,
    DocumentListResponse,
    DocumentRead,
    PassageListResponse,
    PassageRead,
    TextDocumentIngestRequest,
)
from memory_ai.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["Documents"])


def get_document_service(db: Annotated[Session, Depends(get_db)]) -> DocumentService:
    return DocumentService(db)


@router.post(
    "/upload",
    response_model=DocumentIngestResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    service: Annotated[DocumentService, Depends(get_document_service)],
    user_id: Annotated[UUID, Form()],
    file: Annotated[UploadFile, File()],
    title: Annotated[str | None, Form()] = None,
    chunk_size: Annotated[int | None, Form(gt=0)] = None,
    chunk_overlap: Annotated[int | None, Form(ge=0)] = None,
) -> DocumentIngestResponse:
    data = await file.read(settings.MAX_UPLOAD_SIZE_BYTES + 1)
    clean_title = title.strip() if title and title.strip() else None
    document, passages = service.ingest_upload(
        user_id=user_id,
        data=data,
        filename=file.filename,
        mime_type=file.content_type,
        title=clean_title,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    return DocumentIngestResponse(
        document=DocumentRead.model_validate(document),
        passage_count=len(passages),
        passages=[PassageRead.model_validate(p) for p in passages],
    )


@router.post(
    "/text",
    response_model=DocumentIngestResponse,
    status_code=status.HTTP_201_CREATED,
)
def ingest_text_document(
    payload: TextDocumentIngestRequest,
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentIngestResponse:
    document, passages = service.ingest_text(payload)
    return DocumentIngestResponse(
        document=DocumentRead.model_validate(document),
        passage_count=len(passages),
        passages=[PassageRead.model_validate(p) for p in passages],
    )


@router.get("", response_model=DocumentListResponse)
def list_documents(
    user_id: Annotated[UUID, Query()],
    service: Annotated[DocumentService, Depends(get_document_service)],
    source_type: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> DocumentListResponse:
    items, total = service.list_documents(
        user_id,
        source_type=source_type,
        limit=limit,
        offset=offset,
    )
    return DocumentListResponse(
        items=[DocumentRead.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{document_id}", response_model=DocumentRead)
def get_document(
    document_id: UUID,
    user_id: Annotated[UUID, Query()],
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentRead:
    document = service.get_document(user_id, document_id)
    return DocumentRead.model_validate(document)


@router.get("/{document_id}/passages", response_model=PassageListResponse)
def list_document_passages(
    document_id: UUID,
    user_id: Annotated[UUID, Query()],
    service: Annotated[DocumentService, Depends(get_document_service)],
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PassageListResponse:
    items, total = service.list_passages(
        user_id,
        document_id,
        limit=limit,
        offset=offset,
    )
    return PassageListResponse(
        document_id=document_id,
        items=[PassageRead.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )
