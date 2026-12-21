class AIConfigurationError(Exception):
    """Local AI inference cannot run because its configuration is invalid."""


class AIProviderError(Exception):
    """A local Ollama request failed or returned an invalid response."""
