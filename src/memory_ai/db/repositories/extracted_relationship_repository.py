from __future__ import annotations

from sqlalchemy.orm import Session

from memory_ai.db.models.extracted_relationship import ExtractedRelationship
from memory_ai.db.repositories.extraction_base import BaseExtractionChildRepository


class ExtractedRelationshipRepository(
    BaseExtractionChildRepository[ExtractedRelationship],
):
    """Database operations for ``ExtractedRelationship`` records."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, ExtractedRelationship)
