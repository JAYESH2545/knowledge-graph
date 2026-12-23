from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

import httpx

from memory_ai.core.ai_errors import AIProviderError
from memory_ai.core.config import settings


class OllamaClient:
    """HTTP adapter for the loopback-only Ollama API."""

    def __init__(self, *, transport: httpx.BaseTransport | None = None) -> None:
        self.base_url = settings.OLLAMA_BASE_URL
        self.timeout = settings.OLLAMA_REQUEST_TIMEOUT_SECONDS
        self.transport = transport

    def _request(
        self,
        method: str,
        path: str,
        *,
        payload: dict[str, Any] | None = None,
    ) -> Any:
        try:
            with httpx.Client(
                base_url=self.base_url,
                timeout=self.timeout,
                transport=self.transport,
                trust_env=False,
            ) as client:
                response = client.request(method, path, json=payload)
                response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise AIProviderError("The local Ollama request timed out.") from exc
        except httpx.ConnectError as exc:
            raise AIProviderError(
                "Cannot reach local Ollama at the configured loopback address. "
                "Start Ollama and verify the configured models are installed."
            ) from exc
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            if status_code == 404:
                raise AIProviderError(
                    "Ollama could not find the requested local model. "
                    "Pull the configured model with `ollama pull <model>`."
                ) from exc
            if status_code == 429:
                raise AIProviderError(
                    "Local Ollama is busy; wait for the current inference request to finish."
                ) from exc
            if status_code == 400:
                raise AIProviderError(
                    "Ollama rejected the request. Check the configured local model and input."
                ) from exc
            if status_code == 500:
                try:
                    provider_body = exc.response.json()
                except (ValueError, TypeError):
                    provider_body = {}
                provider_error = (
                    provider_body.get("error", "")
                    if isinstance(provider_body, dict)
                    else ""
                )
                if isinstance(provider_error, str) and any(
                    marker in provider_error.lower()
                    for marker in ("memory", "out of memory", "cuda allocation")
                ):
                    raise AIProviderError(
                        "Ollama could not load the model with the available memory. "
                        "Close other applications or select a smaller local model."
                    ) from exc
                raise AIProviderError(
                    "Local Ollama failed to initialize or run the model. "
                    "Check Ollama logs, model compatibility, and available memory."
                ) from exc
            raise AIProviderError(
                f"Local Ollama returned HTTP {status_code}."
            ) from exc
        except httpx.HTTPError as exc:
            raise AIProviderError("The local Ollama response could not be read.") from exc

        try:
            return response.json()
        except (ValueError, TypeError) as exc:
            raise AIProviderError("Local Ollama returned invalid JSON.") from exc

    def embed(self, model: str, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        self._require_installed_local_model(model)
        payload = self._request(
            "POST",
            "/api/embed",
            payload={"model": model, "input": list(texts), "truncate": False},
        )
        raw_vectors = payload.get("embeddings") if isinstance(payload, dict) else None
        if not isinstance(raw_vectors, list) or len(raw_vectors) != len(texts):
            raise AIProviderError("Local Ollama returned an incomplete embedding batch.")

        vectors: list[list[float]] = []
        for raw_vector in raw_vectors:
            if not isinstance(raw_vector, list) or not raw_vector:
                raise AIProviderError("Local Ollama returned an empty embedding.")
            if any(
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                for value in raw_vector
            ):
                raise AIProviderError("Local Ollama returned a non-numeric embedding.")
            vectors.append([float(value) for value in raw_vector])
        return vectors

    def generate(
        self,
        model: str,
        messages: Sequence[dict[str, str]],
        *,
        response_format: str | dict[str, Any] | None = None,
        temperature: float | None = None,
    ) -> str:
        self._require_installed_local_model(model)
        request_payload: dict[str, Any] = {
            "model": model,
            "messages": list(messages),
            "stream": False,
        }
        if response_format is not None:
            request_payload["format"] = response_format
        if temperature is not None:
            request_payload["options"] = {"temperature": temperature}
        payload = self._request("POST", "/api/chat", payload=request_payload)
        message = payload.get("message") if isinstance(payload, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise AIProviderError("Local Ollama returned an empty assistant response.")
        return content.strip()

    def list_models(self) -> list[str]:
        payload = self._request("GET", "/api/tags")
        raw_models = payload.get("models") if isinstance(payload, dict) else None
        if not isinstance(raw_models, list):
            raise AIProviderError("Local Ollama returned an invalid model list.")
        names = [
            item["name"]
            for item in raw_models
            if isinstance(item, dict) and isinstance(item.get("name"), str)
        ]
        return names

    def _require_installed_local_model(self, model: str) -> None:
        if "cloud" in model.lower():
            raise AIProviderError("Ollama cloud models are disabled in local-only mode.")
        installed = self.list_models()
        if model not in installed and not (
            ":" not in model and f"{model}:latest" in installed
        ):
            raise AIProviderError(
                f"Local Ollama model {model!r} is not installed. "
                f"Install it locally with `ollama pull {model}`."
            )
