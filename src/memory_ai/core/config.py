from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Memory-Centric AI"
    DEBUG: bool = True

    DATABASE_URL: str = "postgresql+psycopg://postgres:password@localhost:5432/memory_ai"

    OPENAI_API_KEY: str = ""

    LLM_MODEL: str = ""
    EMBEDDING_MODEL: str = ""
    EMBEDDING_DIMENSION: int = 1536

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


settings = Settings()