from __future__ import annotations

import json

import httpx
import pytest
from pydantic import ValidationError

from memory_ai.api.routes.ai import get_local_ai_status
from memory_ai.core.ai_errors import AIProviderError
from memory_ai.core.config import Settings, settings
from memory_ai.embeddings.service import EmbeddingService
from memory_ai.llm.service import LLMService
from memory_ai.ollama.client import OllamaClient


def test_local_ollama_embedding_and_chat_protocol() -> None:
    requests: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.url.path == "/api/tags":
            return httpx.Response(
                200,
                json={
                    "models": [
                        {"name": settings.OLLAMA_CHAT_MODEL},
                        {"name": f"{settings.OLLAMA_EMBEDDING_MODEL}:latest"},
                    ],
                },
            )
        if request.url.path == "/api/embed":
            payload = json.loads(request.content)
            assert payload["model"] == settings.OLLAMA_EMBEDDING_MODEL
            return httpx.Response(
                200,
                json={"embeddings": [[0.25] * settings.OLLAMA_EMBEDDING_DIMENSION]},
            )
        assert request.url.path == "/api/chat"
        payload = json.loads(request.content)
        assert payload["model"] == settings.OLLAMA_CHAT_MODEL
        assert payload["stream"] is False
        return httpx.Response(
            200,
            json={"message": {"content": "A local test completion."}},
        )

    client = OllamaClient(transport=httpx.MockTransport(respond))
    vectors = EmbeddingService(client).embed_texts(["local test text"])
    completion = LLMService(client).generate(
        [{"role": "user", "content": "Answer locally."}],
    )

    assert len(vectors) == 1
    assert len(vectors[0]) == settings.OLLAMA_EMBEDDING_DIMENSION
    assert all(isinstance(value, float) for value in vectors[0])
    assert completion == "A local test completion."
    assert len(requests) == 4
    assert {request.url.host for request in requests} == {"127.0.0.1"}


def test_embedding_service_rejects_unexpected_dimensions() -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(
                200,
                json={"models": [{"name": settings.OLLAMA_EMBEDDING_MODEL}]},
            )
        return httpx.Response(200, json={"embeddings": [[0.1, 0.2]]})

    transport = httpx.MockTransport(respond)
    with pytest.raises(AIProviderError, match="dimension"):
        EmbeddingService(OllamaClient(transport=transport)).embed_texts(["text"])


def test_ollama_errors_are_reported_without_response_body() -> None:
    transport = httpx.MockTransport(
        lambda _request: httpx.Response(404, json={"error": "private model detail"})
    )
    with pytest.raises(AIProviderError, match="ollama pull") as error:
        OllamaClient(transport=transport).list_models()
    assert "private model detail" not in str(error.value)


def test_uninstalled_models_are_not_sent_to_ollama_for_inference() -> None:
    requests: list[str] = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request.url.path)
        return httpx.Response(200, json={"models": []})

    client = OllamaClient(transport=httpx.MockTransport(respond))
    with pytest.raises(AIProviderError, match="not installed"):
        client.generate("missing-local-model", [{"role": "user", "content": "test"}])
    assert requests == ["/api/tags"]


def test_cloud_model_names_are_rejected() -> None:
    with pytest.raises(ValidationError, match="cloud models"):
        Settings(
            _env_file=None,
            DATABASE_URL="postgresql+psycopg://local/test",
            OLLAMA_CHAT_MODEL="qwen2.5:3b-cloud",
        )


def test_ollama_base_url_must_be_loopback_only() -> None:
    with pytest.raises(ValidationError, match="loopback"):
        Settings(
            _env_file=None,
            DATABASE_URL="postgresql+psycopg://local/test",
            OLLAMA_BASE_URL="https://example.com",
        )


def test_local_runtime_rejects_non_positive_dimensions_and_timeouts() -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            DATABASE_URL="postgresql+psycopg://local/test",
            OLLAMA_EMBEDDING_DIMENSION=0,
        )
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            DATABASE_URL="postgresql+psycopg://local/test",
            OLLAMA_REQUEST_TIMEOUT_SECONDS=0,
        )


def test_local_status_recognizes_latest_model_tag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        OllamaClient,
        "list_models",
        lambda _self: ["qwen2.5:3b", "nomic-embed-text:latest"],
    )
    status = get_local_ai_status()
    assert status.connected is True
    assert status.ready is True
    assert status.chat_model_available is True
    assert status.embedding_model_available is True


def test_local_status_is_not_ready_when_a_required_model_is_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        OllamaClient,
        "list_models",
        lambda _self: [settings.OLLAMA_CHAT_MODEL],
    )
    status = get_local_ai_status()
    assert status.connected is True
    assert status.ready is False
    assert status.chat_model_available is True
    assert status.embedding_model_available is False
    assert "ollama pull" in (status.error or "")


def test_local_status_reports_unavailable_runtime(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unavailable(_self: OllamaClient) -> list[str]:
        raise AIProviderError("Local Ollama is unavailable.")

    monkeypatch.setattr(OllamaClient, "list_models", unavailable)
    status = get_local_ai_status()
    assert status.connected is False
    assert status.ready is False
    assert status.chat_model_available is False
    assert status.embedding_model_available is False
    assert status.error == "Local Ollama is unavailable."


def test_ollama_memory_errors_are_friendly_and_sanitized() -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(
                200,
                json={"models": [{"name": settings.OLLAMA_CHAT_MODEL}]},
            )
        return httpx.Response(
            500,
            json={"error": "model needs 32 GiB memory; private runner details"},
        )

    client = OllamaClient(transport=httpx.MockTransport(respond))
    with pytest.raises(AIProviderError, match="available memory") as error:
        client.generate(
            settings.OLLAMA_CHAT_MODEL,
            [{"role": "user", "content": "local test"}],
        )
    assert "private runner details" not in str(error.value)
