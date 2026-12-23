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


class ExtractedFact(Base):
    __tablename__ = "extracted_facts"
    __table_args__ = (
        UniqueConstraint(
            "run_id",
            "source_passage_id",
            "fact_hash",
            name="uq_extracted_fact_source_hash",
        ),
        CheckConstraint(
            "assertion_status IN ('asserted', 'reported', 'uncertain')",
            name="check_extracted_fact_assertion_status",
        ),
        CheckConstraint(
            "confidence >= 0 AND confidence <= 1",
            name="check_extracted_fact_confidence",
        ),
        CheckConstraint(
            "valid_until IS NULL OR valid_from IS NULL OR valid_until >= valid_from",
            name="check_extracted_fact_valid_time",
        ),
        Index("ix_extracted_facts_user_document", "user_id", "document_id"),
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

    subject: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    predicate: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    object_value: Mapped[str] = mapped_column(
        String(1000),
        nullable=False,
    )

    fact_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    assertion_status: Mapped[str] = mapped_column(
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

    valid_time_expression: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    valid_from: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    valid_until: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    valid_time_precision: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    valid_time_resolution: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    fact_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    run: Mapped[SemanticExtractionRun] = relationship(back_populates="facts")
    user: Mapped[User] = relationship()
    document: Mapped[Document] = relationship()
    source_passage: Mapped[Passage] = relationship()
