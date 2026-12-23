from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from memory_ai.db.models.semantic_extraction_run import SemanticExtractionRun
from memory_ai.db.repositories.base import UNSET, BaseRepository, _UnsetType


class SemanticExtractionRunRepository(BaseRepository[SemanticExtractionRun]):
    """Database operations for ``SemanticExtractionRun`` records."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, SemanticExtractionRun)

    def create(
        self,
        *,
        user_id: UUID,
        document_id: UUID,
        extractor_version: str,
        model_name: str,
        status: str = "processing",
        source_hash: str | None = None,
        started_at: datetime | None = None,
    ) -> SemanticExtractionRun:
        run = SemanticExtractionRun(
            user_id=user_id,
            document_id=document_id,
            extractor_version=extractor_version,
            model_name=model_name,
            status=status,
            source_hash=source_hash,
            started_at=started_at if started_at is not None else datetime.now(UTC),
        )
        return self._save(run)

    def get_by_id_for_user(
        self,
        run_id: UUID,
        user_id: UUID,
    ) -> SemanticExtractionRun | None:
        stmt = select(SemanticExtractionRun).where(
            SemanticExtractionRun.id == run_id,
            SemanticExtractionRun.user_id == user_id,
        )
        return self.db.scalar(stmt)

    def get_by_document_version_model(
        self,
        document_id: UUID,
        extractor_version: str,
        model_name: str,
    ) -> SemanticExtractionRun | None:
        stmt = select(SemanticExtractionRun).where(
            SemanticExtractionRun.document_id == document_id,
            SemanticExtractionRun.extractor_version == extractor_version,
            SemanticExtractionRun.model_name == model_name,
        )
        return self.db.scalar(stmt)

    def list_by_document(
        self,
        document_id: UUID,
        user_id: UUID,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[SemanticExtractionRun]:
        stmt = (
            select(SemanticExtractionRun)
            .where(
                SemanticExtractionRun.document_id == document_id,
                SemanticExtractionRun.user_id == user_id,
            )
            .order_by(
                SemanticExtractionRun.created_at.desc(),
                SemanticExtractionRun.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt))

    def update_progress(
        self,
        run: SemanticExtractionRun,
        *,
        status: str | _UnsetType = UNSET,
        error: str | None | _UnsetType = UNSET,
        entity_count: int | _UnsetType = UNSET,
        fact_count: int | _UnsetType = UNSET,
        relationship_count: int | _UnsetType = UNSET,
        temporal_count: int | _UnsetType = UNSET,
        metadata_count: int | _UnsetType = UNSET,
        completed_at: datetime | None | _UnsetType = UNSET,
    ) -> SemanticExtractionRun:
        return self._apply_updates(
            run,
            status=status,
            error=error,
            entity_count=entity_count,
            fact_count=fact_count,
            relationship_count=relationship_count,
            temporal_count=temporal_count,
            metadata_count=metadata_count,
            completed_at=completed_at,
        )
