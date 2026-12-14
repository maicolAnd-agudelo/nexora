"""Construcción del proveedor de IA a partir de la configuración guardada."""

from collections.abc import Callable

from nexora.core.exceptions import ValidationFailedError
from nexora.infrastructure.ai import AIProvider, OllamaProvider
from nexora.modules.ai.models import AIConfig

type ProviderFactory = Callable[[AIConfig], AIProvider]

NOT_CONFIGURED = "La IA no está configurada: define base_url con PUT /ai/config."


class AINotConfiguredError(ValidationFailedError):
    """Se pidió usar la IA sin haberla configurado (HTTP 422)."""

    def __init__(self) -> None:
        super().__init__(NOT_CONFIGURED)


def build_provider(config: AIConfig) -> AIProvider:
    if config.base_url is None:
        raise AINotConfiguredError()
    # Hoy solo Ollama; OpenAI o Claude serán otra implementación de AIProvider.
    return OllamaProvider(
        base_url=config.base_url,
        model=config.model,
        timeout_seconds=config.timeout_seconds,
        context_tokens=config.context_tokens,
    )


def model_installed(model: str, available: list[str]) -> bool:
    """Ollama lista "qwen2.5:latest"; se acepta también "qwen2.5"."""
    return model in available or f"{model}:latest" in available
