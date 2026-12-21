from pydantic import BaseModel


class LocalAIStatus(BaseModel):
    connected: bool
    ready: bool
    base_url: str
    chat_model: str
    chat_model_available: bool
    embedding_model: str
    embedding_model_available: bool
    available_models: list[str]
    error: str | None = None
