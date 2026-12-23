import ipaddress
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    APP_NAME: str = "Memory-Centric AI"
    DEBUG: bool = False

    DATABASE_URL: str

    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434"
    OLLAMA_CHAT_MODEL: str = "qwen2.5:3b"
    OLLAMA_EXTRACTION_MODEL: str = "qwen2.5:7b"
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"
    OLLAMA_EMBEDDING_DIMENSION: int = Field(default=768, gt=0)
    OLLAMA_REQUEST_TIMEOUT_SECONDS: float = Field(default=120.0, gt=0)
    EXTRACTION_VERSION: str = "v1"
    EXTRACTION_MAX_RETRIES: int = Field(default=1, ge=0, le=3)
    RETRIEVAL_LIMIT: int = 5
    RETRIEVAL_MIN_SCORE: float = 0.25
    MAX_HISTORY_MESSAGES: int = 20

    MAX_UPLOAD_SIZE_BYTES: int = 10 * 1024 * 1024
    DEFAULT_CHUNK_SIZE: int = 1000
    DEFAULT_CHUNK_OVERLAP: int = 200
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ]

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    @field_validator("OLLAMA_BASE_URL", mode="before")
    @classmethod
    def require_loopback_ollama_url(cls, value: str | None) -> str:
        normalized = (value or "http://127.0.0.1:11434").strip().rstrip("/")
        parsed = urlsplit(normalized)
        hostname = (parsed.hostname or "").lower()
        try:
            is_loopback = ipaddress.ip_address(hostname).is_loopback
        except ValueError:
            is_loopback = False

        try:
            valid_port = parsed.port is None or 1 <= parsed.port <= 65535
        except ValueError as exc:
            raise ValueError("OLLAMA_BASE_URL must use a valid local port.") from exc
        if (
            parsed.scheme != "http"
            or not is_loopback
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
            or not valid_port
        ):
            raise ValueError(
                "OLLAMA_BASE_URL must be an HTTP loopback address, such as "
                "http://127.0.0.1:11434."
            )
        return normalized

    @field_validator(
        "OLLAMA_CHAT_MODEL",
        "OLLAMA_EXTRACTION_MODEL",
        "OLLAMA_EMBEDDING_MODEL",
        mode="before",
    )
    @classmethod
    def require_model_name(cls, value: str | None) -> str:
        if not value or not value.strip():
            raise ValueError("Ollama model names must not be empty.")
        model = value.strip()
        if "cloud" in model.lower():
            raise ValueError("Ollama cloud models are not allowed in local-only mode.")
        return model


settings = Settings()