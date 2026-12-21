from __future__ import annotations

from collections.abc import Sequence

from memory_ai.core.config import settings
from memory_ai.ollama.client import OllamaClient


class LLMService:
    """Local Ollama chat adapter with explicit failure handling."""

    def __init__(self, client: OllamaClient | None = None) -> None:
        self.model = settings.OLLAMA_CHAT_MODEL
        self.client = client or OllamaClient()

    def generate(self, messages: Sequence[dict[str, str]]) -> str:
        return self.client.generate(self.model, messages)
