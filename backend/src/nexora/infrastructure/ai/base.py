"""Contrato de los proveedores de IA (Ollama hoy; OpenAI o Claude después)."""

from typing import Any, Protocol


class AIError(Exception):
    """El proveedor de IA no respondió o devolvió una respuesta inválida."""


class AIProvider(Protocol):
    """Llamadas bloqueantes: usarlas fuera del hilo de eventos (asyncio.to_thread)."""

    model: str

    def list_models(self) -> list[str]:
        """Modelos disponibles en el proveedor. Lanza AIError si no responde."""
        ...

    def generate_json(self, system: str, prompt: str, schema: dict[str, Any]) -> dict[str, Any]:
        """Respuesta forzada a cumplir el esquema JSON. Lanza AIError si falla."""
        ...

    def generate_text(self, system: str, prompt: str) -> str:
        """Respuesta en texto libre. Lanza AIError si falla."""
        ...

    def close(self) -> None:
        """Libera la conexión."""
        ...
