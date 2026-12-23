from __future__ import annotations

from sqlalchemy.orm import Session

from memory_ai.db.models.extracted_temporal_mention import ExtractedTemporalMention
from memory_ai.db.repositories.extraction_base import BaseExtractionChildRepository


class ExtractedTemporalMentionRepository(
    BaseExtractionChildRepository[ExtractedTemporalMention],
):
    """Database operations for ``ExtractedTemporalMention`` records."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, ExtractedTemporalMention)
