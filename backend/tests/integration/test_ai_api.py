"""Pruebas de la API de IA con un proveedor falso: no se conecta a Ollama."""

import re
from collections.abc import Callable, Iterator
from datetime import date
from typing import Any

import httpx2
import pytest
from fastapi.testclient import TestClient

from nexora.infrastructure.ai import AIError
from nexora.modules.ai.dependencies import get_provider_factory
from nexora.modules.contents.dependencies import get_http_client

OLLAMA_URL = "http://ollama.local:11434"
TENIS = "Final de tenis en Wimbledon"
FUTBOL = "Clasico de futbol en Bogota"

ARTICLE_HTML = """
<html><head><title>Final de tenis</title></head><body><article>
<h1>Final de tenis en Wimbledon</h1>
<p>La final masculina de Wimbledon se definió en cinco sets después de casi cuatro horas de
juego, en un partido que mantuvo en vilo a los aficionados del All England Club.</p>
<p>El campeón levantó su segundo título en Londres y se consolidó como el número uno del
mundo, con una temporada en la que también ganó dos torneos Masters.</p>
<p>Los organizadores destacaron la asistencia récord y anunciaron mejoras en las canchas
para la próxima edición del torneo, que se jugará otra vez a comienzos del verano.</p>
</article></body></html>
"""


class FakeProvider:
    """Puntúa 90 los titulares que mencionan "tenis" y 10 los demás.

    `omit` simula un modelo que se salta ids: título -> cuántas llamadas lo omite.
    """

    model = "fake"

    def __init__(self) -> None:
        self.fail = False
        self.models = ["gemma3:4b", "qwen2.5:latest"]
        self.prompts: list[str] = []
        self.omit: dict[str, int] = {}
        self.closed = 0

    def list_models(self) -> list[str]:
        if self.fail:
            raise AIError("Ollama no responde.")
        return self.models

    def generate_json(self, system: str, prompt: str, schema: dict[str, Any]) -> dict[str, Any]:
        if self.fail:
            raise AIError("Ollama no responde.")
        self.prompts.append(prompt)
        scores = []
        for number, line in re.findall(r"^\[(\d+)\] (.+)$", prompt, re.MULTILINE):
            skipped = next((title for title in self.omit if title in line), None)
            if skipped and self.omit[skipped] > 0:
                self.omit[skipped] -= 1
                continue
            scores.append({"id": int(number), "score": 90 if "tenis" in line.lower() else 10})
        return {"scores": scores}

    def generate_text(self, system: str, prompt: str) -> str:
        if self.fail:
            raise AIError("Ollama no responde.")
        self.prompts.append(prompt)
        return "Resumen de prueba sobre tenis."

    def close(self) -> None:
        self.closed += 1


@pytest.fixture
def provider(client: TestClient) -> Iterator[FakeProvider]:
    fake = FakeProvider()
    overrides = client.app.dependency_overrides  # type: ignore[attr-defined]
    overrides[get_provider_factory] = lambda: lambda config: fake
    yield fake
    overrides.pop(get_provider_factory, None)


@pytest.fixture
def pages(client: TestClient) -> Iterator[None]:
    """Las noticias se 'descargan' de un servidor falso."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, text=ARTICLE_HTML)

    fake_client = httpx2.AsyncClient(transport=httpx2.MockTransport(handler))
    overrides = client.app.dependency_overrides  # type: ignore[attr-defined]
    overrides[get_http_client] = lambda: fake_client
    yield
    overrides.pop(get_http_client, None)


@pytest.fixture
def edition(fake_embedder: object, seed_articles: Callable[..., date]) -> date:
    return seed_articles(TENIS, FUTBOL)


def configure(client: TestClient, **values: Any) -> dict[str, Any]:
    response = client.put("/ai/config", json={"base_url": OLLAMA_URL, **values})
    assert response.status_code == 200, response.text
    return response.json()


def ai_test(client: TestClient, **body: Any) -> Any:
    return client.post("/ai/test", json={"keyword": "tenis", **body})


# ------------------------------------------------------------------ configuración


def test_default_config_is_not_configured(client: TestClient) -> None:
    config = client.get("/ai/config").json()

    assert config["base_url"] is None
    assert config["model"] == "qwen2.5:latest"
    assert config["context_tokens"] == 4096


def test_config_is_saved(client: TestClient) -> None:
    saved = configure(client, model="gemma3:4b", candidates_per_keyword=10)

    config = client.get("/ai/config").json()
    assert config == saved
    assert (config["base_url"], config["model"]) == (OLLAMA_URL, "gemma3:4b")
    assert config["candidates_per_keyword"] == 10
    assert config["updated_at"] is not None


def test_invalid_config_is_rejected(client: TestClient) -> None:
    assert client.put("/ai/config", json={"base_url": "ftp://x"}).status_code == 422
    assert client.put("/ai/config", json={"context_tokens": 10}).status_code == 422
    assert client.put("/ai/config", json={"desconocido": 1}).status_code == 422


# ------------------------------------------------------------------------ estado


def test_status_when_not_configured(client: TestClient) -> None:
    status = client.get("/ai/status").json()

    assert status["configured"] is False
    assert status["reachable"] is False
    assert "no está configurada" in status["error"]


def test_status_with_reachable_provider(client: TestClient, provider: FakeProvider) -> None:
    configure(client, model="qwen2.5")  # Sin etiqueta: equivale a qwen2.5:latest.

    status = client.get("/ai/status").json()

    assert status["reachable"] is True
    assert status["model_available"] is True
    assert status["error"] is None
    assert provider.closed == 1


def test_status_with_missing_model(client: TestClient, provider: FakeProvider) -> None:
    configure(client, model="llama3.1:latest")

    status = client.get("/ai/status").json()

    assert status["reachable"] is True
    assert status["model_available"] is False
    assert "no está instalado" in status["error"]


def test_status_when_provider_is_down(client: TestClient, provider: FakeProvider) -> None:
    configure(client)
    provider.fail = True

    status = client.get("/ai/status").json()

    assert status["reachable"] is False
    assert "no responde" in status["error"]


# ------------------------------------------------------------------------ prueba


def test_ai_test_requires_configuration(client: TestClient, edition: date) -> None:
    assert ai_test(client).status_code == 422


def test_ai_test_scores_candidates(
    client: TestClient, provider: FakeProvider, edition: date
) -> None:
    configure(client)

    response = ai_test(client, summarize=False)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total_articles"] == 2
    scores = {candidate["title"]: candidate["ai_score"] for candidate in body["candidates"]}
    assert scores == {TENIS: 90, FUTBOL: 10}
    assert body["unscored"] == 0
    assert body["candidates"][0]["title"] == TENIS
    assert body["summary"] is None


def test_omitted_headlines_are_asked_again(
    client: TestClient, provider: FakeProvider, edition: date
) -> None:
    configure(client)
    provider.omit = {FUTBOL: 1}  # Lo omite en la primera llamada.

    body = ai_test(client, summarize=False).json()

    scores = {candidate["title"]: candidate["ai_score"] for candidate in body["candidates"]}
    assert scores == {TENIS: 90, FUTBOL: 10}
    assert body["unscored"] == 0
    assert len(provider.prompts) == 2
    assert FUTBOL in provider.prompts[1] and TENIS not in provider.prompts[1]


def test_headlines_never_scored_are_null_not_zero(
    client: TestClient, provider: FakeProvider, edition: date
) -> None:
    configure(client)
    provider.omit = {FUTBOL: 2}  # Lo omite también en el reintento.

    body = ai_test(client, summarize=False).json()

    assert body["unscored"] == 1
    assert body["candidates"][-1]["title"] == FUTBOL
    assert body["candidates"][-1]["ai_score"] is None


def test_ai_test_summarizes_full_articles(
    client: TestClient, provider: FakeProvider, pages: None, edition: date
) -> None:
    configure(client)

    body = ai_test(client).json()

    assert body["summary"] == "Resumen de prueba sobre tenis."
    [source] = body["summary_sources"]
    assert source["title"] == TENIS
    assert source["method"] == "trafilatura"
    assert source["partial"] is False
    assert "cinco sets" in provider.prompts[-1]  # El resumen usó la noticia completa.


def test_ai_test_can_try_another_model(
    client: TestClient, provider: FakeProvider, edition: date
) -> None:
    configure(client)

    body = ai_test(client, summarize=False, model="gemma3:4b").json()

    assert body["model"] == "gemma3:4b"
    assert client.get("/ai/config").json()["model"] == "qwen2.5:latest"


def test_ai_test_reports_provider_failure(
    client: TestClient, provider: FakeProvider, edition: date
) -> None:
    configure(client)
    provider.fail = True

    response = ai_test(client)

    assert response.status_code == 502
    assert "no responde" in response.json()["detail"]
