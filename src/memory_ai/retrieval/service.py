from __future__ import annotations

import math
from dataclasses import dataclass
from uuid import UUID

from memory_ai.core.config import settings
from memory_ai.db.models.document import Document
from memory_ai.db.models.passage import Passage
from memory_ai.db.repositories import PassageRepository
from memory_ai.embeddings.service import EmbeddingService


@dataclass(frozen=True)
class RetrievedPassage:
    passage: Passage
    document: Document
    score: float

    def source_reference(self) -> dict[str, object]:
        return {
            "document_id": str(self.document.id),
            "title": self.document.title or self.document.filename or "Untitled document",
            "filename": self.document.filename,
            "passage_id": str(self.passage.id),
            "chunk_index": self.passage.chunk_index,
            "page_number": self.passage.page_number,
            "score": round(self.score, 4),
        }


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if not left_norm or not right_norm:
        return 0.0
    return dot / (left_norm * right_norm)


class RetrievalService:
    """Ranks only completed passages belonging to the requested user."""

    def __init__(
        self,
        passages: PassageRepository,
        embeddings: EmbeddingService | None = None,
    ) -> None:
        self.passages = passages
        self.embeddings = embeddings

    def retrieve(
        self,
        user_id: UUID,
        query: str,
        *,
        limit: int | None = None,
    ) -> list[RetrievedPassage]:
        embedding_service = self.embeddings or EmbeddingService()
        query_vector = embedding_service.embed_texts([query])[0]
        candidates = self.passages.list_searchable_for_user(
            user_id,
            embedding_model=embedding_service.model,
            embedding_dimension=embedding_service.dimension,
        )
        ranked: list[RetrievedPassage] = []
        for passage, document in candidates:
            vector = passage.embedding
            if vector is None or len(vector) != len(query_vector):
                continue
            score = _cosine_similarity(query_vector, vector)
            if score >= settings.RETRIEVAL_MIN_SCORE:
                ranked.append(RetrievedPassage(passage, document, score))

        ranked.sort(key=lambda result: (-result.score, result.passage.id.hex))
        max_results = limit if limit is not None else settings.RETRIEVAL_LIMIT
        return ranked[:max(0, max_results)]
