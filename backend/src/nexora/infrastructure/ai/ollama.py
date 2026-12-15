"""Proveedor de IA con Ollama (API /api/chat)."""

import json
from collections.abc import Callable
from typing import Any

import httpx2

from nexora.infrastructure.ai.base import AIError

DEFAULT_RETRIES = 2
STATUS_TIMEOUT_SECONDS = 10
# Conectar es inmediato si el servidor existe: esperar más solo retrasa el respaldo.
# Generar sí puede tardar, y para eso está timeout_seconds de la configuración.
CONNECT_TIMEOUT_SECONDS = 10
KEEP_ALIVE = "10m"  # Mantiene el modelo cargado entre las llamadas de un procesamiento.
# Temperatura 0 en ambos: la misma entrada da la misma salida, y los cambios de los
# prompts se pueden comparar entre ejecuciones.
JSON_TEMPERATURE = 0.0
TEXT_TEMPERATURE = 0.0


def _parse_json(content: str) -> dict[str, Any]:
    data = json.loads(content)
    if not isinstance(data, dict):
        raise ValueError("La respuesta JSON no es un objeto.")
    return data


def _parse_text(content: str) -> str:
    text = content.strip()
    if not text:
        raise ValueError("La respuesta está vacía.")
    return text


class OllamaProvider:
    def __init__(
        self,
        base_url: str,
        model: str,
        timeout_seconds: float,
        context_tokens: int,
        retries: int = DEFAULT_RETRIES,
        transport: httpx2.BaseTransport | None = None,
    ) -> None:
        self.model = model
        self._context_tokens = context_tokens
        self._retries = retries
        self._base_url = base_url.rstrip("/")
        self._client = httpx2.Client(
            base_url=self._base_url,
            timeout=httpx2.Timeout(timeout_seconds, connect=CONNECT_TIMEOUT_SECONDS),
            transport=transport,
        )

    def close(self) -> None:
        self._client.close()

    def list_models(self) -> list[str]:
        try:
            response = self._client.get("/api/tags", timeout=STATUS_TIMEOUT_SECONDS)
            response.raise_for_status()
            return sorted(model["name"] for model in response.json().get("models", []))
        except (httpx2.HTTPError, ValueError, KeyError, TypeError) as exc:
            raise AIError(f"No se pudo consultar Ollama: {exc}") from exc

    def generate_json(self, system: str, prompt: str, schema: dict[str, Any]) -> dict[str, Any]:
        return self._chat(system, prompt, schema, JSON_TEMPERATURE, _parse_json)

    def generate_text(self, system: str, prompt: str) -> str:
        return self._chat(system, prompt, None, TEXT_TEMPERATURE, _parse_text)

    def _chat[T](
        self,
        system: str,
        prompt: str,
        schema: dict[str, Any] | None,
        temperature: float,
        parse: Callable[[str], T],
    ) -> T:
        payload: dict[str, Any] = {
            "model": self.model,
            "stream": False,
            "keep_alive": KEEP_ALIVE,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "options": {"num_ctx": self._context_tokens, "temperature": temperature},
        }
        if schema is not None:
            payload["format"] = schema  # Salida estructurada: Ollama la fuerza al esquema.

        last_error: Exception | None = None
        for _ in range(self._retries + 1):
            try:
                response = self._client.post("/api/chat", json=payload)
                response.raise_for_status()
                return parse(response.json()["message"]["content"])
            except (httpx2.ConnectError, httpx2.ConnectTimeout) as exc:
                # Sin conexión no tiene sentido reintentar: el servidor no está.
                raise AIError(f"No se pudo conectar con Ollama en {self._base_url}: {exc}") from exc
            except (httpx2.HTTPError, ValueError, KeyError, TypeError) as exc:
                last_error = exc
        raise AIError(
            f"Ollama ({self.model}) no dio una respuesta válida tras "
            f"{self._retries + 1} intentos: {last_error}"
        ) from last_error
