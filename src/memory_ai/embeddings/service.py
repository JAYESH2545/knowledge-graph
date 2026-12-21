from __future__ import annotations

from collections.abc import Sequence

from memory_ai.core.ai_errors import AIProviderError
from memory_ai.core.config import settings
from memory_ai.ollama.client import OllamaClient


class EmbeddingService:
    """Creates local Ollama embeddings; never substitutes synthetic vectors."""

    def __init__(self, client: OllamaClient | None = None) -> None:
        self.model = settings.OLLAMA_EMBEDDING_MODEL
        self.dimension = settings.OLLAMA_EMBEDDING_DIMENSION
        self.client = client or OllamaClient()

    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors = self.client.embed(self.model, texts)
        if any(len(vector) != self.dimension for vector in vectors):
            raise AIProviderError(
                "Local Ollama returned an embedding with a dimension that does not "
                f"match {self.model} ({self.dimension})."
            )
        return vectors
