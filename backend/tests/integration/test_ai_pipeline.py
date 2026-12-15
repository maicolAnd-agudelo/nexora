"""Pruebas del modo IA en el procesamiento diario, con IA, feeds, páginas y correo falsos."""

import re
from collections.abc import Iterator
from datetime import date, timedelta
from typing import Any

import httpx2
import pytest
from fastapi.testclient import TestClient

from nexora.core.clock import utc_now
from nexora.core.config import get_settings
from nexora.core.editions import current_edition, edition_window
from nexora.core.enums import UserRole
from nexora.core.locks import TaskName, task_lock
from nexora.infrastructure.ai import AIError
from nexora.infrastructure.email import OutgoingEmail
from nexora.infrastructure.feeds import FeedEntry
from nexora.infrastructure.persistence import BaseStorage
from nexora.modules.ai.dependencies import get_provider_factory
from nexora.modules.contents.dependencies import get_http_client
from nexora.modules.deliveries.dependencies import get_email_sender
from nexora.modules.scraping.dependencies import get_feed_reader
from nexora.modules.users.models import User
from nexora.modules.users.repository import UserRepository

FEED_URL = "https://medio.example.com/rss"
OLLAMA_URL = "http://ollama.local:11434"
TENIS = "Final de tenis en Wimbledon"
FUTBOL = "Clasico de futbol en Bogota"
SUMMARY = "Resumen de prueba sobre tenis."
ADMIN_EMAIL = "admin@example.com"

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


# ----------------------------------------------------------------------- falsos


class FakeFeedReader:
    def __init__(self) -> None:
        self.entries: list[FeedEntry] = []

    async def read(self, url: str) -> list[FeedEntry]:
        return list(self.entries)


class FakeEmailSender:
    def __init__(self) -> None:
        self.sent: list[OutgoingEmail] = []

    def send(self, email: OutgoingEmail) -> None:
        self.sent.append(email)

    def to(self, address: str) -> list[OutgoingEmail]:
        return [email for email in self.sent if email.to_address == address]


class FakeProvider:
    """Puntúa 90 los titulares que mencionan "tenis" y 10 los demás. Cuenta las llamadas."""

    model = "fake"

    def __init__(self) -> None:
        self.fail = False
        self.json_calls = 0
        self.text_calls = 0

    def list_models(self) -> list[str]:
        return ["qwen2.5:latest"]

    def generate_json(self, system: str, prompt: str, schema: dict[str, Any]) -> dict[str, Any]:
        self.json_calls += 1
        if self.fail:
            raise AIError("Ollama no responde.")
        lines = re.findall(r"^\[(\d+)\] (.+)$", prompt, re.MULTILINE)
        return {
            "scores": [
                {"id": int(number), "score": 90 if "tenis" in line.lower() else 10}
                for number, line in lines
            ]
        }

    def generate_text(self, system: str, prompt: str) -> str:
        self.text_calls += 1
        if self.fail:
            raise AIError("Ollama no responde.")
        return SUMMARY

    def close(self) -> None:
        pass


# --------------------------------------------------------------------- fixtures


@pytest.fixture
def edition() -> date:
    return current_edition(get_settings())


@pytest.fixture
def outbox(client: TestClient) -> Iterator[FakeEmailSender]:
    fake = FakeEmailSender()
    overrides = client.app.dependency_overrides  # type: ignore[attr-defined]
    overrides[get_email_sender] = lambda: fake
    yield fake
    overrides.pop(get_email_sender, None)


@pytest.fixture
def provider(client: TestClient) -> Iterator[FakeProvider]:
    fake = FakeProvider()
    overrides = client.app.dependency_overrides  # type: ignore[attr-defined]
    overrides[get_provider_factory] = lambda: lambda config: fake
    yield fake
    overrides.pop(get_provider_factory, None)


@pytest.fixture
def news(client: TestClient, fake_embedder: object, edition: date) -> Iterator[None]:
    """Un medio con dos titulares en la edición; sus páginas se 'descargan' de un falso."""
    reader = FakeFeedReader()
    window = edition_window(get_settings(), edition)
    reader.entries = [
        FeedEntry(
            title=title,
            link=f"https://medio.example.com/{index}",
            description="",
            published_at=window.end - timedelta(hours=3 + index),
            categories=[],
        )
        for index, title in enumerate((TENIS, FUTBOL))
    ]

    def pages(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, text=ARTICLE_HTML)

    http = httpx2.AsyncClient(transport=httpx2.MockTransport(pages))
    overrides = client.app.dependency_overrides  # type: ignore[attr-defined]
    overrides[get_feed_reader] = lambda: reader
    overrides[get_http_client] = lambda: http

    source = {"name": "Medio", "type": "rss", "feeds": [{"url": FEED_URL, "section": "Deportes"}]}
    response = client.post("/sources", json=source)
    assert response.status_code < 300, response.text
    yield
    overrides.pop(get_feed_reader, None)
    overrides.pop(get_http_client, None)


@pytest.fixture
def admin(storage: BaseStorage) -> User:
    now = utc_now()
    user = User(
        name="Admin",
        email=ADMIN_EMAIL,
        role=UserRole.ADMIN,
        password_hash="sin-uso",
        created_at=now,
        updated_at=now,
    )
    return UserRepository(storage).add(user)


def configure_ai(client: TestClient) -> None:
    response = client.put("/ai/config", json={"base_url": OLLAMA_URL})
    assert response.status_code == 200, response.text


def subscribe(client: TestClient, email: str, **subscription: Any) -> None:
    user = {
        "name": email.split("@")[0].title(),
        "email": email,
        "role": "subscriber",
        "subscription": {"threshold": 60, "mode": "ai", **subscription},
    }
    response = client.post("/users", json=user)
    assert response.status_code == 201, response.text


def process(client: TestClient, edition: date, **params: Any) -> dict[str, Any]:
    response = client.post("/processing/run", params={"edition": edition.isoformat(), **params})
    assert response.status_code == 200, response.text
    return response.json()


def step(run: dict[str, Any], name: str) -> dict[str, Any]:
    return next(item for item in run["steps"] if item["name"] == name)


# ----------------------------------------------------------------------- pruebas


def test_ai_topic_gets_scored_summarized_and_emailed(
    client: TestClient, news: None, provider: FakeProvider, outbox: FakeEmailSender, edition: date
) -> None:
    configure_ai(client)
    subscribe(client, "ana@example.com", keywords=["tenis"])

    run = process(client, edition)

    assert run["status"] == "completed"
    ai = step(run, "ai")
    assert ai["status"] == "success"
    assert ai["summary"]["matches"] == 1  # El de fútbol (10) no supera el umbral de 60.
    assert ai["summary"]["summaries_created"] == 1
    assert ai["summary"]["fallback_keywords"] == 0
    [email] = outbox.to("ana@example.com")
    assert TENIS in email.text and FUTBOL not in email.text
    assert SUMMARY in email.text
    assert "Resumen generado con IA a partir de 1 noticia" in email.text
    assert SUMMARY in email.html
    # La limpieza borra también los textos descargados y los resúmenes.
    cleanup = step(run, "cleanup")["summary"]
    assert cleanup["article_contents"] == 1
    assert cleanup["summaries"] == 1


def test_exact_names_match_literally_and_get_a_summary(
    client: TestClient, news: None, provider: FakeProvider, outbox: FakeEmailSender, edition: date
) -> None:
    configure_ai(client)
    subscribe(client, "bea@example.com", exact_keywords=["Wimbledon"])

    run = process(client, edition)

    assert run["status"] == "completed"
    assert provider.json_calls == 0  # Los nombres exactos no pasan por el score de IA.
    [email] = outbox.to("bea@example.com")
    assert "Mención exacta" in email.text
    assert SUMMARY in email.text


def test_users_with_the_same_news_share_one_summary(
    client: TestClient, news: None, provider: FakeProvider, outbox: FakeEmailSender, edition: date
) -> None:
    configure_ai(client)
    subscribe(client, "ana@example.com", keywords=["tenis"])
    subscribe(client, "carlos@example.com", keywords=["Tenis"])

    run = process(client, edition)

    assert step(run, "ai")["summary"]["summaries_created"] == 1
    assert provider.text_calls == 1
    assert provider.json_calls == 1  # "tenis" y "Tenis" son la misma palabra.
    for address in ("ana@example.com", "carlos@example.com"):
        [email] = outbox.to(address)
        assert SUMMARY in email.text


def test_real_run_reuses_the_summaries_of_the_dry_run(
    client: TestClient, news: None, provider: FakeProvider, outbox: FakeEmailSender, edition: date
) -> None:
    configure_ai(client)
    subscribe(client, "ana@example.com", keywords=["tenis"])

    dry = process(client, edition, dry_run="true")
    real = process(client, edition)

    assert step(dry, "ai")["summary"]["summaries_created"] == 1
    assert step(real, "ai")["summary"]["summaries_reused"] == 1
    assert step(real, "ai")["summary"]["summaries_created"] == 0
    assert provider.text_calls == 1
    assert len(outbox.to("ana@example.com")) == 1


def test_ai_failure_falls_back_and_alerts_the_admins(
    client: TestClient,
    news: None,
    provider: FakeProvider,
    outbox: FakeEmailSender,
    admin: User,
    edition: date,
) -> None:
    configure_ai(client)
    subscribe(client, "ana@example.com", keywords=["tenis", "futbol"])
    provider.fail = True

    run = process(client, edition)

    assert run["status"] == "completed_with_errors"
    ai = step(run, "ai")
    assert ai["status"] == "partial"
    assert "respaldo" in ai["error"]
    assert ai["summary"]["fallback_keywords"] == 2
    assert provider.json_calls == 1  # Tras el primer error no se vuelve a llamar a la IA.
    assert provider.text_calls == 0
    # Respaldo semántico: las dos palabras aparecen literalmente en un titular.
    [email] = outbox.to("ana@example.com")
    assert TENIS in email.text and FUTBOL in email.text
    assert "Resumen no disponible hoy." in email.text
    [alert] = outbox.to(ADMIN_EMAIL)
    assert "Procesamiento con errores" in alert.subject
    assert "Modo IA: con errores" in alert.text


def test_ai_not_configured_uses_the_fallback(
    client: TestClient, news: None, provider: FakeProvider, outbox: FakeEmailSender, edition: date
) -> None:
    subscribe(client, "ana@example.com", keywords=["tenis"])

    run = process(client, edition)

    assert run["status"] == "completed_with_errors"
    assert "no está configurada" in step(run, "ai")["error"]
    assert provider.json_calls == provider.text_calls == 0
    [email] = outbox.to("ana@example.com")
    assert TENIS in email.text
    assert "Resumen no disponible hoy." in email.text


def test_dry_run_with_ai_errors_sends_nothing(
    client: TestClient,
    news: None,
    provider: FakeProvider,
    outbox: FakeEmailSender,
    admin: User,
    edition: date,
) -> None:
    configure_ai(client)
    subscribe(client, "ana@example.com", keywords=["tenis"])
    provider.fail = True

    run = process(client, edition, dry_run="true")

    assert run["status"] == "completed_with_errors"
    assert step(run, "delivery")["summary"]["would_send"] == 1
    assert outbox.sent == []  # Ni el correo diario ni el aviso a los administradores.


def test_without_ai_users_the_step_does_nothing(
    client: TestClient, news: None, provider: FakeProvider, outbox: FakeEmailSender, edition: date
) -> None:
    run = process(client, edition)

    assert run["status"] == "completed"
    assert step(run, "ai")["status"] == "success"
    assert step(run, "ai")["summary"]["users"] == 0
    assert provider.json_calls == provider.text_calls == 0


# ------------------------------------------------------------- POST /ai/run


def collect(client: TestClient) -> None:
    response = client.post("/scraping/collect")
    assert response.status_code < 300, response.text


def test_manual_ai_run_saves_matches_and_summaries(
    client: TestClient, news: None, provider: FakeProvider, outbox: FakeEmailSender, edition: date
) -> None:
    configure_ai(client)
    subscribe(client, "ana@example.com", keywords=["tenis"])
    collect(client)

    response = client.post("/ai/run")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["edition"] == edition.isoformat()  # Por defecto, la edición en curso.
    assert body["matches"] == 1
    assert body["summaries_created"] == 1
    assert body["error"] is None
    matches = client.get("/matching/matches", params={"edition": edition.isoformat()}).json()
    assert [(match["mode"], match["article_id"] is not None) for match in matches] == [("ai", True)]
    assert outbox.sent == []  # Solo calcula: no envía correos.


def test_manual_ai_run_reports_the_fallback(
    client: TestClient, news: None, provider: FakeProvider, edition: date
) -> None:
    configure_ai(client)
    subscribe(client, "ana@example.com", keywords=["tenis"])
    collect(client)
    provider.fail = True

    body = client.post("/ai/run", params={"edition": edition.isoformat()}).json()

    assert body["fallback_keywords"] == 1
    assert body["summaries_missing"] == 1
    assert "respaldo" in body["error"]


def test_manual_ai_run_waits_for_other_calculations(
    client: TestClient, news: None, provider: FakeProvider
) -> None:
    configure_ai(client)
    subscribe(client, "ana@example.com", keywords=["tenis"])

    with task_lock(get_settings(), TaskName.MATCHING, "Cálculo ocupado."):
        response = client.post("/ai/run")

    assert response.status_code == 409
