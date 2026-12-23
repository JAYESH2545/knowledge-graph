from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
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
    from memory_ai.db.models.passage import Passage
    from memory_ai.db.models.semantic_extraction_run import SemanticExtractionRun
    from memory_ai.db.models.user import User


class ExtractedEntity(Base):
    __tablename__ = "extracted_entities"
    __table_args__ = (
        UniqueConstraint(
            "id",
            "run_id",
            "user_id",
            "document_id",
            "source_passage_id",
            name="uq_extracted_entity_relationship_target",
        ),
        UniqueConstraint(
            "run_id",
            "source_passage_id",
            "normalized_name",
            "entity_type",
            name="uq_extracted_entity_source_key",
        ),
        CheckConstraint(
            "confidence >= 0 AND confidence <= 1",
            name="check_extracted_entity_confidence",
        ),
        Index("ix_extracted_entities_user_type", "user_id", "entity_type"),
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

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    normalized_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    entity_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    aliases: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    confidence: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    run: Mapped[SemanticExtractionRun] = relationship(back_populates="entities")
    user: Mapped[User] = relationship()
    document: Mapped[Document] = relationship()
    source_passage: Mapped[Passage] = relationship()
