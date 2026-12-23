from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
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
    from memory_ai.db.models.extracted_entity import ExtractedEntity
    from memory_ai.db.models.passage import Passage
    from memory_ai.db.models.semantic_extraction_run import SemanticExtractionRun
    from memory_ai.db.models.user import User


class ExtractedRelationship(Base):
    __tablename__ = "extracted_relationships"
    __table_args__ = (
        UniqueConstraint(
            "run_id",
            "source_passage_id",
            "relationship_hash",
            name="uq_extracted_relationship_source_hash",
        ),
        CheckConstraint(
            "assertion_status IN ('asserted', 'reported', 'uncertain')",
            name="check_extracted_relationship_assertion_status",
        ),
        CheckConstraint(
            "confidence >= 0 AND confidence <= 1",
            name="check_extracted_relationship_confidence",
        ),
        Index("ix_extracted_relationships_user_document", "user_id", "document_id"),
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

    subject_entity_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("extracted_entities.id", ondelete="CASCADE"),
        nullable=False,
    )

    object_entity_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("extracted_entities.id", ondelete="CASCADE"),
        nullable=False,
    )

    predicate: Mapped[str] = mapped_column(
        String(150),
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

    relationship_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    run: Mapped[SemanticExtractionRun] = relationship(back_populates="relationships")
    user: Mapped[User] = relationship()
    document: Mapped[Document] = relationship()
    source_passage: Mapped[Passage] = relationship()
    subject_entity: Mapped[ExtractedEntity] = relationship(
        foreign_keys=[subject_entity_id],
    )
    object_entity: Mapped[ExtractedEntity] = relationship(
        foreign_keys=[object_entity_id],
    )
