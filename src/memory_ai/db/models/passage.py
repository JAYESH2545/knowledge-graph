from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from memory_ai.db.base import Base

if TYPE_CHECKING:
    from memory_ai.db.models.document import Document

PASSAGE_UUID_NAMESPACE = uuid.UUID("a4b95a7a-26e7-4c36-9f61-5f4c85b8d9f0")


def build_passage_id(document_id: uuid.UUID, chunk_index: int) -> uuid.UUID:
    """Derive a deterministic UUID for a passage within a source document."""
    return uuid.uuid5(PASSAGE_UUID_NAMESPACE, f"{document_id}:{chunk_index}")


class Passage(Base):
    __tablename__ = "passages"

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "chunk_index",
            name="uq_passages_document_chunk_index",
        ),
        Index(
            "uq_passages_document_chunk_hash_canonical",
            "document_id",
            "chunk_hash",
            unique=True,
            postgresql_where=text("duplicate_of_id IS NULL"),
            sqlite_where=text("duplicate_of_id IS NULL"),
        ),
        CheckConstraint("chunk_index >= 0", name="check_passage_chunk_index"),
        CheckConstraint(
            "page_number IS NULL OR page_number >= 1",
            name="check_passage_page_number",
        ),
        CheckConstraint("char_count >= 0", name="check_passage_char_count"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"),
        index=True,
    )

    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    page_number: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    filename: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    char_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    chunk_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    duplicate_of_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("passages.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    embedding: Mapped[list[float] | None] = mapped_column(
        JSON,
        nullable=True,
    )

    embedding_model: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )

    embedding_dimension: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    passage_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        JSON,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    document: Mapped[Document] = relationship(
        back_populates="passages",
    )
