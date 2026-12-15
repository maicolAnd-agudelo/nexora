"""Pruebas del aviso a los administradores cuando un procesamiento real termina mal."""

from collections.abc import Iterator
from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from nexora.core.clock import utc_now
from nexora.core.config import get_settings
from nexora.core.editions import current_edition, edition_window
from nexora.core.enums import UserRole
from nexora.core.locks import TaskName, task_lock
from nexora.infrastructure.email import EmailSendError, OutgoingEmail
from nexora.infrastructure.feeds import FeedEntry
from nexora.infrastructure.persistence import BaseStorage
from nexora.modules.deliveries.dependencies import get_email_sender
from nexora.modules.scraping.dependencies import get_feed_reader
from nexora.modules.users.models import User
from nexora.modules.users.repository import UserRepository

FEED_URL = "https://medio.example.com/rss"
TENIS = "Final de tenis en Wimbledon"
ACTIVE_ADMIN = "activa@example.com"
PAUSED_ADMIN = "pausada@example.com"
SUBSCRIBER = "ana@example.com"


class FakeFeedReader:
    def __init__(self, entries: list[FeedEntry]) -> None:
        self.entries = entries

    async def read(self, url: str) -> list[FeedEntry]:
        return list(self.entries)


class FakeEmailSender:
    def __init__(self) -> None:
        self.sent: list[OutgoingEmail] = []
        self.failing: set[str] = set()

    def send(self, email: OutgoingEmail) -> None:
        if email.to_address in self.failing:
            raise EmailSendError("Buzón no disponible.")
        self.sent.append(email)

    def addresses(self) -> list[str]:
        return [email.to_address for email in self.sent]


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
def prepared(client: TestClient, storage: BaseStorage, edition: date) -> Iterator[None]:
    """Un titular, un suscriptor semántico y dos administradores (uno pausado)."""
    window = edition_window(get_settings(), edition)
    reader = FakeFeedReader(
        [
            FeedEntry(
                title=TENIS,
                link="https://medio.example.com/tenis",
                description="",
                published_at=window.end - timedelta(hours=3),
                categories=[],
            )
        ]
    )
    overrides = client.app.dependency_overrides  # type: ignore[attr-defined]
    overrides[get_feed_reader] = lambda: reader

    source = {"name": "Medio", "type": "rss", "feeds": [{"url": FEED_URL, "section": "General"}]}
    assert client.post("/sources", json=source).status_code < 300
    user = {
        "name": "Ana",
        "email": SUBSCRIBER,
        "role": "subscriber",
        "subscription": {"exact_keywords": ["tenis"], "threshold": 70, "mode": "semantic"},
    }
    assert client.post("/users", json=user).status_code == 201

    now = utc_now()
    users = UserRepository(storage)
    for email, enabled in ((ACTIVE_ADMIN, True), (PAUSED_ADMIN, False)):
        users.add(
            User(
                name=email.split("@")[0].title(),
                email=email,
                role=UserRole.ADMIN,
                password_hash="sin-uso",
                enabled=enabled,
                created_at=now,
                updated_at=now,
            )
        )
    yield
    overrides.pop(get_feed_reader, None)


def process(client: TestClient, edition: date, **params: Any) -> dict[str, Any]:
    response = client.post("/processing/run", params={"edition": edition.isoformat(), **params})
    assert response.status_code == 200, response.text
    return response.json()


def test_failed_run_alerts_only_the_active_admins(
    client: TestClient, prepared: None, outbox: FakeEmailSender, edition: date
) -> None:
    with task_lock(get_settings(), TaskName.MATCHING, "Cálculo ocupado."):
        run = process(client, edition)

    assert run["status"] == "failed"
    assert outbox.addresses() == [ACTIVE_ADMIN]  # Ni la pausada ni el suscriptor.
    [alert] = outbox.sent
    assert "El procesamiento falló" in alert.subject
    assert "Coincidencias: falló" in alert.text
    assert "Ya hay un cálculo de coincidencias en curso." in alert.text
    assert run["id"] in alert.text


def test_successful_run_sends_no_alert(
    client: TestClient, prepared: None, outbox: FakeEmailSender, edition: date
) -> None:
    run = process(client, edition)

    assert run["status"] == "completed"
    assert outbox.addresses() == [SUBSCRIBER]


def test_failed_dry_run_sends_no_alert(
    client: TestClient, prepared: None, outbox: FakeEmailSender, edition: date
) -> None:
    with task_lock(get_settings(), TaskName.MATCHING, "Cálculo ocupado."):
        run = process(client, edition, dry_run="true")

    assert run["status"] == "failed"
    assert outbox.sent == []


def test_retrying_run_does_not_alert_yet(
    client: TestClient, prepared: None, outbox: FakeEmailSender, edition: date
) -> None:
    outbox.failing = {SUBSCRIBER}

    run = process(client, edition)

    assert run["status"] == "retrying"  # Aún quedan reintentos: todavía no se avisa.
    assert outbox.sent == []


def test_alert_failure_does_not_change_the_result(
    client: TestClient, prepared: None, outbox: FakeEmailSender, edition: date
) -> None:
    outbox.failing = {ACTIVE_ADMIN}

    with task_lock(get_settings(), TaskName.MATCHING, "Cálculo ocupado."):
        run = process(client, edition)

    assert run["status"] == "failed"
    assert outbox.sent == []
