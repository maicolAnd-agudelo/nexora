"""Pruebas del proveedor Ollama con respuestas falsas: no se conecta a la red."""

import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from nexora.infrastructure.ai import AIError, OllamaProvider

SCHEMA = {"type": "object", "properties": {"ok": {"type": "boolean"}}}


def make_provider(
    handler: Callable[[httpx2.Request], httpx2.Response], retries: int = 2
) -> OllamaProvider:
    return OllamaProvider(
        base_url="http://ollama.local:11434/",
        model="qwen2.5:latest",
        timeout_seconds=5,
        context_tokens=4096,
        retries=retries,
        transport=httpx2.MockTransport(handler),
    )


def chat_reply(content: str) -> httpx2.Response:
    return httpx2.Response(200, json={"message": {"role": "assistant", "content": content}})


def test_generate_json_sends_schema_and_options() -> None:
    sent: list[dict[str, Any]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path == "/api/chat"
        sent.append(json.loads(request.content))
        return chat_reply('{"ok": true}')

    result = make_provider(handler).generate_json("sistema", "pregunta", SCHEMA)

    assert result == {"ok": True}
    [payload] = sent
    assert payload["format"] == SCHEMA
    assert payload["stream"] is False
    assert payload["options"] == {"num_ctx": 4096, "temperature": 0.0}
    assert [message["role"] for message in payload["messages"]] == ["system", "user"]


def test_invalid_json_is_retried() -> None:
    replies = iter(["esto no es json", '{"ok": true}'])

    def handler(request: httpx2.Request) -> httpx2.Response:
        return chat_reply(next(replies))

    assert make_provider(handler).generate_json("s", "p", SCHEMA) == {"ok": True}


def test_gives_up_after_the_retries() -> None:
    calls = 0

    def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        return httpx2.Response(500, json={"error": "fallo"})

    with pytest.raises(AIError, match="3 intentos"):
        make_provider(handler, retries=2).generate_text("s", "p")
    assert calls == 3


def test_generate_text_rejects_empty_answers() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return chat_reply("   ")

    with pytest.raises(AIError):
        make_provider(handler, retries=0).generate_text("s", "p")


def test_list_models() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path == "/api/tags"
        return httpx2.Response(
            200, json={"models": [{"name": "qwen2.5:latest"}, {"name": "gemma3:4b"}]}
        )

    assert make_provider(handler).list_models() == ["gemma3:4b", "qwen2.5:latest"]


def test_list_models_when_ollama_is_down() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("conexión rechazada", request=request)

    with pytest.raises(AIError, match="No se pudo consultar Ollama"):
        make_provider(handler).list_models()


def test_generate_text_uses_temperature_zero() -> None:
    sent: list[dict[str, Any]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(json.loads(request.content))
        return chat_reply("Un resumen.")

    assert make_provider(handler).generate_text("s", "p") == "Un resumen."
    [payload] = sent
    assert payload["options"]["temperature"] == 0.0
    assert "format" not in payload
