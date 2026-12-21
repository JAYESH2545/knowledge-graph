from fastapi import APIRouter

from memory_ai.core.ai_errors import AIProviderError
from memory_ai.core.config import settings
from memory_ai.ollama.client import OllamaClient
from memory_ai.schemas.ai import LocalAIStatus

router = APIRouter(prefix="/ai", tags=["Local AI"])


def _is_installed(configured_model: str, installed_models: list[str]) -> bool:
    if configured_model in installed_models:
        return True
    return ":" not in configured_model and f"{configured_model}:latest" in installed_models


@router.get("/status", response_model=LocalAIStatus)
def get_local_ai_status() -> LocalAIStatus:
    try:
        installed_models = OllamaClient().list_models()
    except AIProviderError as exc:
        return LocalAIStatus(
            connected=False,
            ready=False,
            base_url=settings.OLLAMA_BASE_URL,
            chat_model=settings.OLLAMA_CHAT_MODEL,
            chat_model_available=False,
            embedding_model=settings.OLLAMA_EMBEDDING_MODEL,
            embedding_model_available=False,
            available_models=[],
            error=str(exc),
        )

    chat_available = _is_installed(settings.OLLAMA_CHAT_MODEL, installed_models)
    embedding_available = _is_installed(
        settings.OLLAMA_EMBEDDING_MODEL,
        installed_models,
    )
    missing = []
    if not chat_available:
        missing.append(f"`ollama pull {settings.OLLAMA_CHAT_MODEL}`")
    if not embedding_available:
        missing.append(f"`ollama pull {settings.OLLAMA_EMBEDDING_MODEL}`")
    return LocalAIStatus(
        connected=True,
        ready=chat_available and embedding_available,
        base_url=settings.OLLAMA_BASE_URL,
        chat_model=settings.OLLAMA_CHAT_MODEL,
        chat_model_available=chat_available,
        embedding_model=settings.OLLAMA_EMBEDDING_MODEL,
        embedding_model_available=embedding_available,
        available_models=installed_models,
        error=f"Install missing local models with {' and '.join(missing)}." if missing else None,
    )
