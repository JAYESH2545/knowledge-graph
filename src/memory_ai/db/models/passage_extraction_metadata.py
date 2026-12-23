from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from memory_ai.db.base import Base

if TYPE_CHECKING:
    from memory_ai.db.models.document import Document
    from memory_ai.db.models.passage import Passage
    from memory_ai.db.models.semantic_extraction_run import SemanticExtractionRun
    from memory_ai.db.models.user import User


class PassageExtractionMetadata(Base):
    __tablename__ = "passage_extraction_metadata"
    __table_args__ = (
        UniqueConstraint(
            "run_id",
            "source_passage_id",
            name="uq_passage_extraction_metadata_source",
        ),
        Index(
            "ix_passage_extraction_metadata_user_document",
            "user_id",
            "document_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("semantic_extraction_runs.id", ondelete="CASCADE"),
        index=True,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"),
        index=True,
    )

    source_passage_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("passages.id", ondelete="CASCADE"),
        index=True,
    )

    extracted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    topics: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    categories: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    keywords: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    document_type: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    relevant_dates: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    contextual_labels: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    run: Mapped[SemanticExtractionRun] = relationship(
        back_populates="passage_metadata",
    )
    user: Mapped[User] = relationship()
    document: Mapped[Document] = relationship()
    source_passage: Mapped[Passage] = relationship()
