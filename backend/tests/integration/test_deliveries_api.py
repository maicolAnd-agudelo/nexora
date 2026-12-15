"""Pruebas del envío del correo diario con un remitente falso: no se envía nada real."""

from collections.abc import Callable, Iterator
from datetime import date
from typing import Any

import pytest
from fastapi.testclient import TestClient

from nexora.core.config import get_settings
from nexora.infrastructure.email import EmailSendError, OutgoingEmail
from nexora.modules.deliveries.dependencies import get_email_sender

TENIS = "Final de tenis en Wimbledon"
FUTBOL = "Clasico de futbol en Bogota"
TEST_ADDRESS = "yo@example.com"


class FakeEmailSender:
    def __init__(self) -> None:
        self.sent: list[OutgoingEmail] = []
        self.failing: set[str] = set()

    def send(self, email: OutgoingEmail) -> None:
        if email.to_address in self.failing:
            raise EmailSendError("Buzón no disponible.")
        self.sent.append(email)


@pytest.fixture
def outbox(client: TestClient) -> Iterator[FakeEmailSender]:
    sender = FakeEmailSender()
    overrides = client.app.dependency_overrides  # type: ignore[attr-defined]
    overrides[get_email_sender] = lambda: sender
    yield sender
    overrides.pop(get_email_sender, None)


@pytest.fixture
def edition(fake_embedder: object, seed_articles: Callable[..., date]) -> date:
    return seed_articles(TENIS, FUTBOL)


@pytest.fixture
def one_item_per_keyword(client: TestClient) -> Iterator[None]:
    limited = get_settings().model_copy(update={"email_max_items_per_keyword": 1})
    overrides = client.app.dependency_overrides  # type: ignore[attr-defined]
    overrides[get_settings] = lambda: limited
    yield
    overrides.pop(get_settings, None)


def subscription(
    keywords: list[str] | None = None,
    exact_keywords: list[str] | None = None,
    mode: str = "semantic",
) -> dict[str, Any]:
    return {
        "keywords": keywords or [],
        "exact_keywords": exact_keywords or [],
        "threshold": 70,
        "mode": mode,
    }


def create_subscriber(
    client: TestClient,
    email: str,
    keywords: list[str] | None = None,
    exact_keywords: list[str] | None = None,
    mode: str = "semantic",
) -> dict[str, Any]:
    payload = {
        "name": email.split("@")[0].capitalize(),
        "email": email,
        "role": "subscriber",
        "subscription": subscription(keywords, exact_keywords, mode),
    }
    response = client.post("/users", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def send(client: TestClient, **params: Any) -> dict[str, Any]:
    client.post("/matching/run")
    response = client.post("/deliveries/send", params=params)
    assert response.status_code == 200, response.text
    return response.json()


# ---------------------------------------------------------------------- envío


def test_sends_one_email_per_subscriber(
    client: TestClient, edition: date, outbox: FakeEmailSender
) -> None:
    create_subscriber(client, "ana@example.com", ["tenis"])
    create_subscriber(client, "luis@example.com", ["fútbol"])

    result = send(client)

    assert result["sent"] == 2
    assert {email.to_address for email in outbox.sent} == {"ana@example.com", "luis@example.com"}
    assert all("Tus noticias del" in email.subject for email in outbox.sent)


def test_admins_receive_only_with_subscription(
    client: TestClient, edition: date, outbox: FakeEmailSender
) -> None:
    password = "contraseña-segura-2026"
    for email, sub in (
        ("jefa@example.com", subscription(["tenis"])),
        ("soporte@example.com", None),
    ):
        payload = {
            "name": "Admin",
            "email": email,
            "role": "admin",
            "password": password,
            "subscription": sub,
        }
        assert client.post("/users", json=payload).status_code == 201

    result = send(client)

    assert result["sent"] == 1
    assert [email.to_address for email in outbox.sent] == ["jefa@example.com"]


def test_email_lists_matches_and_keywords_without_news(
    client: TestClient, edition: date, outbox: FakeEmailSender
) -> None:
    create_subscriber(client, "ana@example.com", ["tenis", "natación"])

    send(client)

    [email] = outbox.sent
    for body in (email.html, email.text):
        assert TENIS in body
        assert "natación" in body
        assert "Sin noticias hoy" in body


def test_only_exact_keywords_are_labeled(
    client: TestClient, edition: date, outbox: FakeEmailSender
) -> None:
    create_subscriber(client, "ana@example.com", ["tenis"], exact_keywords=["Bogota"])

    send(client)

    [email] = outbox.sent
    for body in (email.html, email.text):
        assert body.count("Mención exacta") == 1
        assert "Relevancia" not in body


def test_already_sent_is_not_resent_unless_forced(
    client: TestClient, edition: date, outbox: FakeEmailSender
) -> None:
    create_subscriber(client, "ana@example.com", ["tenis"])

    send(client)
    second = send(client)
    assert (second["sent"], second["already_sent"]) == (0, 1)
    assert len(outbox.sent) == 1

    forced = send(client, force="true")
    assert forced["sent"] == 1
    assert len(outbox.sent) == 2


def test_failed_delivery_is_recorded_and_retried(
    client: TestClient, edition: date, outbox: FakeEmailSender
) -> None:
    create_subscriber(client, "ana@example.com", ["tenis"])
    outbox.failing.add("ana@example.com")

    first = send(client)
    assert (first["sent"], first["failed"]) == (0, 1)
    [record] = client.get("/deliveries").json()
    assert record["status"] == "failed"
    assert "Buzón" in record["detail"]

    outbox.failing.clear()
    retry = send(client)
    assert retry["sent"] == 1


def test_ai_mode_users_receive_the_email(
    client: TestClient, edition: date, outbox: FakeEmailSender
) -> None:
    create_subscriber(client, "ana@example.com", ["tenis"], mode="ai")

    result = send(client)

    assert result["sent"] == 1
    assert result["skipped"] == 0


def test_list_deliveries_returns_records(
    client: TestClient, edition: date, outbox: FakeEmailSender
) -> None:
    create_subscriber(client, "ana@example.com", ["tenis"])
    send(client)

    [record] = client.get("/deliveries").json()

    assert record["status"] == "sent"
    assert record["articles"] == 1
    assert record["keywords_without_news"] == []
    assert record["sent_at"] is not None


def test_items_beyond_limit_are_summarized(
    client: TestClient, edition: date, outbox: FakeEmailSender, one_item_per_keyword: None
) -> None:
    # "de" aparece en los dos titulares: con límite 1, uno se muestra y el otro se resume.
    create_subscriber(client, "ana@example.com", exact_keywords=["de"])

    send(client)

    [email] = outbox.sent
    assert "Y 1 noticia más." in email.html
    assert "Y 1 noticia más." in email.text


def test_titles_are_escaped(
    client: TestClient,
    fake_embedder: object,
    seed_articles: Callable[..., date],
    outbox: FakeEmailSender,
) -> None:
    seed_articles("Alerta <script>alert(1)</script> en redes")
    create_subscriber(client, "ana@example.com", exact_keywords=["alerta"])

    send(client)

    [email] = outbox.sent
    assert "&lt;script&gt;" in email.html
    assert "<script>" not in email.html


# ------------------------------------------------------------- vista previa


def test_preview_returns_html_without_sending(
    client: TestClient, edition: date, outbox: FakeEmailSender
) -> None:
    user = create_subscriber(client, "ana@example.com", ["tenis"])
    client.post("/matching/run")

    response = client.get("/deliveries/preview", params={"user_id": user["id"]})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert TENIS in response.text
    assert outbox.sent == []
    assert client.get("/deliveries").json() == []


def test_preview_as_text(client: TestClient, edition: date, outbox: FakeEmailSender) -> None:
    user = create_subscriber(client, "ana@example.com", ["tenis"])
    client.post("/matching/run")

    response = client.get("/deliveries/preview", params={"user_id": user["id"], "text": "true"})

    assert response.headers["content-type"].startswith("text/plain")
    assert TENIS in response.text


def test_preview_unknown_user_returns_404(client: TestClient, outbox: FakeEmailSender) -> None:
    response = client.get("/deliveries/preview", params={"user_id": "no-existe"})
    assert response.status_code == 404


# ------------------------------------------------------------------- pruebas


def test_test_email_checks_configuration(client: TestClient, outbox: FakeEmailSender) -> None:
    response = client.post("/deliveries/test", json={"to": TEST_ADDRESS})

    assert response.status_code == 200
    [email] = outbox.sent
    assert email.to_address == TEST_ADDRESS
    assert email.subject.startswith("[Prueba]")


def test_test_email_with_user_sends_real_digest_without_recording(
    client: TestClient, edition: date, outbox: FakeEmailSender
) -> None:
    user = create_subscriber(client, "ana@example.com", ["tenis"])
    client.post("/matching/run")

    response = client.post("/deliveries/test", json={"to": TEST_ADDRESS, "user_id": user["id"]})

    assert response.status_code == 200
    [email] = outbox.sent
    assert email.to_address == TEST_ADDRESS
    assert email.subject.startswith("[Prueba] Nexora · Tus noticias del")
    assert TENIS in email.html
    assert client.get("/deliveries").json() == []


def test_test_email_failure_returns_502(client: TestClient, outbox: FakeEmailSender) -> None:
    outbox.failing.add(TEST_ADDRESS)

    response = client.post("/deliveries/test", json={"to": TEST_ADDRESS})

    assert response.status_code == 502
    assert "Buzón" in response.json()["detail"]
