"""Pruebas del procesamiento desde la API, con lector de feeds y correo falsos."""

from collections.abc import Iterator
from datetime import date, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from nexora.core.config import get_settings
from nexora.core.editions import current_edition, edition_window
from nexora.core.locks import TaskName, task_lock
from nexora.infrastructure.email import EmailSendError, OutgoingEmail
from nexora.infrastructure.feeds import FeedEntry
from nexora.modules.deliveries.dependencies import get_email_sender
from nexora.modules.scraping.dependencies import get_feed_reader

FEED_URL = "https://medio.example.com/rss"
TENIS = "Final de tenis en Wimbledon"


class FakeFeedReader:
    def __init__(self) -> None:
        self.entries: list[FeedEntry] = []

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


def entry(title: str, edition: date) -> FeedEntry:
    window = edition_window(get_settings(), edition)
    return FeedEntry(
        title=title,
        link=f"https://medio.example.com/{title.lower().replace(' ', '-')}",
        description="",
        published_at=window.end - timedelta(hours=3),
        categories=[],
    )


@pytest.fixture
def edition() -> date:
    return current_edition(get_settings())


@pytest.fixture
def reader(client: TestClient) -> Iterator[FakeFeedReader]:
    fake = FakeFeedReader()
    overrides = client.app.dependency_overrides  # type: ignore[attr-defined]
    overrides[get_feed_reader] = lambda: fake
    yield fake
    overrides.pop(get_feed_reader, None)


@pytest.fixture
def outbox(client: TestClient) -> Iterator[FakeEmailSender]:
    fake = FakeEmailSender()
    overrides = client.app.dependency_overrides  # type: ignore[attr-defined]
    overrides[get_email_sender] = lambda: fake
    yield fake
    overrides.pop(get_email_sender, None)


@pytest.fixture
def prepared(client: TestClient, reader: FakeFeedReader, edition: date) -> None:
    """Un medio con un feed, un titular en la edición y un suscriptor que lo sigue."""
    source = {"name": "Medio", "type": "rss", "feeds": [{"url": FEED_URL, "section": "General"}]}
    response = client.post("/sources", json=source)
    assert response.status_code < 300, response.text

    reader.entries = [entry(TENIS, edition)]

    user = {
        "name": "Ana",
        "email": "ana@example.com",
        "role": "subscriber",
        "subscription": {"exact_keywords": ["tenis"], "threshold": 70, "mode": "semantic"},
    }
    response = client.post("/users", json=user)
    assert response.status_code == 201, response.text


def process(client: TestClient, edition: date, **params: Any) -> dict[str, Any]:
    response = client.post("/processing/run", params={"edition": edition.isoformat(), **params})
    assert response.status_code == 200, response.text
    return response.json()


def statuses(run: dict[str, Any]) -> dict[str, str]:
    return {step["name"]: step["status"] for step in run["steps"]}


def step_summary(run: dict[str, Any], name: str) -> dict[str, int]:
    return next(step["summary"] for step in run["steps"] if step["name"] == name)


def articles_of(client: TestClient, edition: date) -> list[Any]:
    return client.get("/articles", params={"edition": edition.isoformat()}).json()


def deliveries_of(client: TestClient, edition: date) -> list[Any]:
    return client.get("/deliveries", params={"edition": edition.isoformat()}).json()


def test_processing_runs_every_step_and_cleans_the_edition(
    client: TestClient, prepared: None, outbox: FakeEmailSender, edition: date
) -> None:
    run = process(client, edition)

    assert run["status"] == "completed"
    assert run["trigger"] == "manual"
    assert run["dry_run"] is False
    assert set(statuses(run).values()) == {"success"}
    assert [email.to_address for email in outbox.sent] == ["ana@example.com"]
    assert articles_of(client, edition) == []
    matches = client.get("/matching/matches", params={"edition": edition.isoformat()})
    assert matches.json() == []
    # El registro de envíos se conserva (tiene su propia retención).
    [delivery] = deliveries_of(client, edition)
    assert delivery["status"] == "sent"


def test_dry_run_sends_nothing_and_keeps_the_data(
    client: TestClient, prepared: None, outbox: FakeEmailSender, edition: date
) -> None:
    run = process(client, edition, dry_run="true")

    assert run["status"] == "completed"
    assert run["dry_run"] is True
    assert statuses(run)["delivery"] == "success"
    assert statuses(run)["cleanup"] == "skipped"
    assert step_summary(run, "delivery") == {"would_send": 1, "skipped": 0, "already_sent": 0}
    assert outbox.sent == []
    assert deliveries_of(client, edition) == []
    assert len(articles_of(client, edition)) == 1


def test_real_run_after_dry_run_still_sends(
    client: TestClient, prepared: None, outbox: FakeEmailSender, edition: date
) -> None:
    process(client, edition, dry_run="true")
    run = process(client, edition)

    assert step_summary(run, "delivery")["sent"] == 1
    assert [email.to_address for email in outbox.sent] == ["ana@example.com"]


def test_failed_step_stops_the_pipeline_and_keeps_the_data(
    client: TestClient, prepared: None, outbox: FakeEmailSender, edition: date
) -> None:
    with task_lock(get_settings(), TaskName.MATCHING, "Cálculo ocupado."):
        run = process(client, edition)

    assert run["status"] == "failed"
    assert statuses(run) == {
        "collection": "success",
        "matching": "failed",
        "ai": "skipped",
        "delivery": "skipped",
        "cleanup": "skipped",
    }
    assert outbox.sent == []
    assert len(articles_of(client, edition)) == 1


def test_concurrent_processing_returns_409(
    client: TestClient, prepared: None, outbox: FakeEmailSender, edition: date
) -> None:
    with task_lock(get_settings(), TaskName.PROCESSING, "Procesamiento ocupado."):
        response = client.post("/processing/run", params={"edition": edition.isoformat()})

    assert response.status_code == 409


def test_runs_are_listed_newest_first(
    client: TestClient, prepared: None, outbox: FakeEmailSender, edition: date
) -> None:
    first = process(client, edition)
    second = process(client, edition)

    runs = client.get("/processing/runs").json()

    assert [run["id"] for run in runs] == [second["id"], first["id"]]


def test_schedule_shows_upcoming_runs(client: TestClient) -> None:
    schedule = client.get("/processing/schedule").json()

    assert len(schedule["next_collections"]) == 3
    next_processing = datetime.fromisoformat(schedule["next_processing"])
    assert next_processing.hour == get_settings().processing_hour
    assert schedule["pending_retries"] == 0
