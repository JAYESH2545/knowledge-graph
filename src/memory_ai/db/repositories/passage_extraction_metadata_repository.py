from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from memory_ai.db.models.passage_extraction_metadata import PassageExtractionMetadata
from memory_ai.db.repositories.extraction_base import BaseExtractionChildRepository


class PassageExtractionMetadataRepository(
    BaseExtractionChildRepository[PassageExtractionMetadata],
):
    """Database operations for ``PassageExtractionMetadata`` records."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, PassageExtractionMetadata)

    def get_by_run_and_passage(
        self,
        run_id: UUID,
        source_passage_id: UUID,
    ) -> PassageExtractionMetadata | None:
        stmt = select(PassageExtractionMetadata).where(
            PassageExtractionMetadata.run_id == run_id,
            PassageExtractionMetadata.source_passage_id == source_passage_id,
        )
        return self.db.scalar(stmt)
