from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from memory_ai.db.base import Base

if TYPE_CHECKING:
    from memory_ai.db.models.document import Document
    from memory_ai.db.models.extracted_entity import ExtractedEntity
    from memory_ai.db.models.extracted_fact import ExtractedFact
    from memory_ai.db.models.extracted_relationship import ExtractedRelationship
    from memory_ai.db.models.extracted_temporal_mention import ExtractedTemporalMention
    from memory_ai.db.models.passage_extraction_metadata import (
        PassageExtractionMetadata,
    )
    from memory_ai.db.models.user import User


class SemanticExtractionRun(Base):
    __tablename__ = "semantic_extraction_runs"
    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "extractor_version",
            "model_name",
            name="uq_semantic_run_document_version_model",
        ),
        CheckConstraint(
            "status IN ('processing', 'completed', 'failed')",
            name="check_semantic_run_status",
        ),
        Index(
            "ix_semantic_runs_user_document_created",
            "user_id",
            "document_id",
            "created_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"),
        index=True,
    )

    extractor_version: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )

    model_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    entity_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    fact_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    relationship_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    temporal_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    metadata_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    source_hash: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )

    user: Mapped[User] = relationship(back_populates="semantic_extraction_runs")
    document: Mapped[Document] = relationship(
        back_populates="semantic_extraction_runs",
    )
    entities: Mapped[list[ExtractedEntity]] = relationship(
        back_populates="run",
        cascade="all, delete-orphan",
    )
    facts: Mapped[list[ExtractedFact]] = relationship(
        back_populates="run",
        cascade="all, delete-orphan",
    )
    relationships: Mapped[list[ExtractedRelationship]] = relationship(
        back_populates="run",
        cascade="all, delete-orphan",
    )
    temporal_mentions: Mapped[list[ExtractedTemporalMention]] = relationship(
        back_populates="run",
        cascade="all, delete-orphan",
    )
    passage_metadata: Mapped[list[PassageExtractionMetadata]] = relationship(
        back_populates="run",
        cascade="all, delete-orphan",
    )
