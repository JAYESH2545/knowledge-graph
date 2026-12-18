from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _strip_optional(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class TextDocumentIngestRequest(BaseModel):
    user_id: UUID
    text: str = Field(min_length=1)
    title: str | None = Field(default=None, max_length=255)
    filename: str | None = Field(default=None, max_length=500)
    source_metadata: dict[str, Any] | None = None
    chunk_size: int | None = Field(default=None, gt=0)
    chunk_overlap: int | None = Field(default=None, ge=0)

    @field_validator("title", "filename")
    @classmethod
    def normalize_optional_strings(cls, value: str | None) -> str | None:
        return _strip_optional(value)


class PassageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    chunk_index: int
    page_number: int | None = None
    filename: str | None = None
    text: str
    char_count: int
    passage_metadata: dict[str, Any] | None = None
    created_at: datetime


class DocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    source_type: str
    filename: str | None = None
    mime_type: str | None = None
    file_size_bytes: int
    content_hash: str
    title: str | None = None
    source_metadata: dict[str, Any] | None = None
    created_at: datetime
    updated_at: datetime


class DocumentIngestResponse(BaseModel):
    document: DocumentRead
    passage_count: int
    passages: list[PassageRead]


class DocumentListResponse(BaseModel):
    items: list[DocumentRead]
    total: int
    limit: int
    offset: int


class PassageListResponse(BaseModel):
    document_id: UUID
    items: list[PassageRead]
    total: int
    limit: int
    offset: int
