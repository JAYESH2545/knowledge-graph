from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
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


class ExtractedTemporalMention(Base):
    __tablename__ = "extracted_temporal_mentions"
    __table_args__ = (
        UniqueConstraint(
            "run_id",
            "source_passage_id",
            "temporal_hash",
            name="uq_extracted_temporal_source_hash",
        ),
        CheckConstraint(
            "confidence >= 0 AND confidence <= 1",
            name="check_extracted_temporal_confidence",
        ),
        CheckConstraint(
            "end_date IS NULL OR start_date IS NULL OR end_date >= start_date",
            name="check_extracted_temporal_date_range",
        ),
        CheckConstraint(
            "resolution IN ('resolved', 'unresolved', 'unknown')",
            name="check_extracted_temporal_resolution",
        ),
        Index("ix_extracted_temporal_user_document", "user_id", "document_id"),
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

    expression: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    event_description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    start_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    end_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    precision: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    resolution: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    evidence: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    confidence: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    temporal_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    run: Mapped[SemanticExtractionRun] = relationship(
        back_populates="temporal_mentions",
    )
    user: Mapped[User] = relationship()
    document: Mapped[Document] = relationship()
    source_passage: Mapped[Passage] = relationship()
