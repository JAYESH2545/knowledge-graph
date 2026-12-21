from __future__ import annotations

from dataclasses import replace
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from memory_ai.db.models.document import Document
from memory_ai.db.models.passage import Passage, build_passage_id
from memory_ai.db.repositories.base import BaseRepository
from memory_ai.ingestion.hashing import hash_chunk_content
from memory_ai.ingestion.types import ChunkedPassage


class PassageRepository(BaseRepository[Passage]):
    """Database operations for ``Passage`` chunk records."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, Passage)

    def create_many(self, passages: list[Passage]) -> list[Passage]:
        if not passages:
            return []
        self.db.add_all(passages)
        self.db.flush()
        for passage in passages:
            self.db.refresh(passage)
        return passages

    def synchronize_for_document(
        self,
        document_id: UUID,
        chunks: list[ChunkedPassage],
    ) -> list[Passage]:
        unique_chunks: list[ChunkedPassage] = []
        positions_by_hash: dict[str, int] = {}
        for chunk in chunks:
            chunk_hash = hash_chunk_content(chunk.text)
            existing_position = positions_by_hash.get(chunk_hash)
            if existing_position is None:
                positions_by_hash[chunk_hash] = len(unique_chunks)
                unique_chunks.append(chunk)
                continue

            first = unique_chunks[existing_position]
            metadata = dict(first.metadata)
            occurrences = list(metadata.get("duplicate_occurrences", []))
            occurrences.append(
                {
                    "chunk_index": chunk.chunk_index,
                    "page_number": chunk.page_number,
                    "filename": chunk.filename,
                    "metadata": dict(chunk.metadata),
                }
            )
            metadata["duplicate_occurrences"] = occurrences
            unique_chunks[existing_position] = replace(first, metadata=metadata)

        existing = {
            passage.chunk_index: passage
            for passage in self.list_by_document(document_id, limit=100000)
        }
        synchronized: list[Passage] = []
        retained_indices = {chunk.chunk_index for chunk in unique_chunks}

        for index, passage in existing.items():
            if index not in retained_indices:
                self.db.delete(passage)
        self.db.flush()

        previous_hashes = {
            index: passage.chunk_hash
            for index, passage in existing.items()
            if index in retained_indices
        }
        for passage in existing.values():
            if passage.chunk_index in retained_indices:
                passage.chunk_hash = hash_chunk_content(
                    f"memory-ai-pending-{passage.id}"
                )
        self.db.flush()

        for chunk in unique_chunks:
            chunk_hash = hash_chunk_content(chunk.text)
            passage = existing.get(chunk.chunk_index)
            if passage is None:
                passage = Passage(
                    id=build_passage_id(document_id, chunk.chunk_index),
                    document_id=document_id,
                    chunk_index=chunk.chunk_index,
                    page_number=chunk.page_number,
                    filename=chunk.filename,
                    text=chunk.text,
                    char_count=chunk.char_count,
                    chunk_hash=chunk_hash,
                    passage_metadata=chunk.metadata,
                )
                self.db.add(passage)
            else:
                if previous_hashes.get(chunk.chunk_index) != chunk_hash:
                    passage.embedding = None
                    passage.embedding_model = None
                    passage.embedding_dimension = None
                passage.page_number = chunk.page_number
                passage.filename = chunk.filename
                passage.text = chunk.text
                passage.char_count = chunk.char_count
                passage.chunk_hash = chunk_hash
                passage.duplicate_of_id = None
                passage.passage_metadata = chunk.metadata
            synchronized.append(passage)

        self.db.flush()
        return synchronized

    def list_by_document(
        self,
        document_id: UUID,
        *,
        limit: int = 100,
        offset: int = 0,
        include_duplicates: bool = False,
    ) -> list[Passage]:
        conditions = [Passage.document_id == document_id]
        if not include_duplicates:
            conditions.append(Passage.duplicate_of_id.is_(None))
        stmt = (
            select(Passage)
            .where(*conditions)
            .order_by(Passage.chunk_index.asc(), Passage.id.asc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt))

    def count_by_document(self, document_id: UUID) -> int:
        stmt = (
            select(func.count())
            .select_from(Passage)
            .where(
                Passage.document_id == document_id,
                Passage.duplicate_of_id.is_(None),
            )
        )
        return int(self.db.scalar(stmt) or 0)

    def list_searchable_for_user(
        self,
        user_id: UUID,
        *,
        embedding_model: str,
        embedding_dimension: int,
    ) -> list[tuple[Passage, Document]]:
        stmt = (
            select(Passage, Document)
            .join(Document, Passage.document_id == Document.id)
            .where(
                Document.user_id == user_id,
                Document.processing_status == "completed",
                Document.duplicate_of_id.is_(None),
                Passage.duplicate_of_id.is_(None),
                Passage.embedding_model == embedding_model,
                Passage.embedding_dimension == embedding_dimension,
                Passage.embedding.is_not(None),
            )
        )
        return [
            (passage, document)
            for passage, document in self.db.execute(stmt)
        ]
