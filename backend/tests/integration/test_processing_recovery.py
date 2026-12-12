"""Pruebas de reintentos, recuperación y retención, llamando al servicio como el worker."""

import asyncio
from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from nexora.core.clock import utc_now
from nexora.core.config import get_settings
from nexora.core.editions import edition_window
from nexora.infrastructure.email import EmailSendError, OutgoingEmail
from nexora.infrastructure.feeds import FeedEntry
from nexora.infrastructure.persistence import BaseStorage, Collection
from nexora.modules.articles.repository import ArticleRepository
from nexora.modules.deliveries.models import Delivery, DeliveryStatus
from nexora.modules.deliveries.repository import DeliveryRepository
from nexora.modules.processing.factory import build_processing_service
from nexora.modules.processing.models import (
    ProcessingRun,
    ProcessingStatus,
    ProcessingTrigger,
    StepName,
    StepStatus,
)
from nexora.modules.processing.repository import ProcessingRunRepository
from nexora.modules.processing.service import (
    INTERRUPTED,
    ProcessingService,
    last_closed_edition,
)

EMAIL = "ana@example.com"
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


def no_embedder(model_name: str) -> Any:
    raise AssertionError("Estas pruebas usan solo palabras exactas: no necesitan el modelo.")


@pytest.fixture
def reader() -> FakeFeedReader:
    return FakeFeedReader()


@pytest.fixture
def outbox() -> FakeEmailSender:
    return FakeEmailSender()


@pytest.fixture
def closed(client: TestClient, reader: FakeFeedReader) -> date:
    """Un medio, un suscriptor y un titular dentro de la última edición cerrada."""
    edition = last_closed_edition(get_settings(), utc_now())
    source = {
        "name": "Medio",
        "type": "rss",
        "feeds": [{"url": "https://medio.example.com/rss", "section": "General"}],
    }
    assert client.post("/sources", json=source).status_code < 300

    window = edition_window(get_settings(), edition)
    reader.entries = [
        FeedEntry(
            title=TENIS,
            link="https://medio.example.com/tenis",
            description="",
            published_at=window.end - timedelta(hours=3),
            categories=[],
        )
    ]
    user = {
        "name": "Ana",
        "email": EMAIL,
        "role": "subscriber",
        "subscription": {"exact_keywords": ["tenis"], "threshold": 70, "mode": "semantic"},
    }
    assert client.post("/users", json=user).status_code == 201
    return edition


def make_service(
    storage: BaseStorage, reader: FakeFeedReader, outbox: FakeEmailSender, **changes: Any
) -> ProcessingService:
    settings = get_settings().model_copy(update=changes)
    return build_processing_service(
        storage, settings, reader, embedder_provider=no_embedder, sender=outbox
    )


def make_due(storage: BaseStorage, run_id: str) -> None:
    storage.update(Collection.PROCESSING_RUNS, run_id, {"next_retry_at": None})


def articles(storage: BaseStorage, edition: date) -> int:
    return len(ArticleRepository(storage).list_by_edition(edition))


# ---------------------------------------------------------------- reintentos


def test_failed_emails_are_retried_until_sent(
    storage: BaseStorage, reader: FakeFeedReader, outbox: FakeEmailSender, closed: date
) -> None:
    service = make_service(storage, reader, outbox)
    outbox.failing.add(EMAIL)

    run = asyncio.run(service.process(closed, ProcessingTrigger.SCHEDULED))

    assert run.status == ProcessingStatus.RETRYING
    assert run.step(StepName.DELIVERY).status == StepStatus.PARTIAL
    assert run.next_retry_at is not None
    assert articles(storage, closed) == 1  # Los datos se conservan para reintentar.

    outbox.failing.clear()
    make_due(storage, run.id)
    [retried] = asyncio.run(service.retry_pending())

    assert retried.status == ProcessingStatus.COMPLETED
    assert retried.delivery_attempts == 2
    assert retried.step(StepName.DELIVERY).status == StepStatus.SUCCESS
    assert retried.step(StepName.CLEANUP).status == StepStatus.SUCCESS
    assert [email.to_address for email in outbox.sent] == [EMAIL]
    assert articles(storage, closed) == 0


def test_exhausted_retries_complete_with_errors(
    storage: BaseStorage, reader: FakeFeedReader, outbox: FakeEmailSender, closed: date
) -> None:
    service = make_service(storage, reader, outbox, delivery_max_retries=1)
    outbox.failing.add(EMAIL)

    run = asyncio.run(service.process(closed, ProcessingTrigger.SCHEDULED))
    make_due(storage, run.id)
    [retried] = asyncio.run(service.retry_pending())

    assert retried.status == ProcessingStatus.COMPLETED_WITH_ERRORS
    assert retried.step(StepName.CLEANUP).status == StepStatus.SUCCESS
    assert articles(storage, closed) == 0


def test_without_retries_completes_with_errors_directly(
    storage: BaseStorage, reader: FakeFeedReader, outbox: FakeEmailSender, closed: date
) -> None:
    service = make_service(storage, reader, outbox, delivery_max_retries=0)
    outbox.failing.add(EMAIL)

    run = asyncio.run(service.process(closed, ProcessingTrigger.SCHEDULED))

    assert run.status == ProcessingStatus.COMPLETED_WITH_ERRORS


def test_retry_waits_until_it_is_due(
    storage: BaseStorage, reader: FakeFeedReader, outbox: FakeEmailSender, closed: date
) -> None:
    service = make_service(storage, reader, outbox)
    outbox.failing.add(EMAIL)
    run = asyncio.run(service.process(closed, ProcessingTrigger.SCHEDULED))

    assert asyncio.run(service.retry_pending()) == []
    latest = ProcessingRunRepository(storage).latest_for(closed)
    assert latest is not None and latest.id == run.id
    assert latest.status == ProcessingStatus.RETRYING


# --------------------------------------------------------------- recuperación


def test_recovery_processes_the_closed_edition_once(
    storage: BaseStorage, reader: FakeFeedReader, outbox: FakeEmailSender, closed: date
) -> None:
    service = make_service(storage, reader, outbox)

    run = asyncio.run(service.process_closed_edition(ProcessingTrigger.RECOVERY))

    assert run is not None
    assert (run.edition, run.trigger, run.status) == (
        closed,
        ProcessingTrigger.RECOVERY,
        ProcessingStatus.COMPLETED,
    )
    assert asyncio.run(service.process_closed_edition(ProcessingTrigger.RECOVERY)) is None


def test_dry_run_does_not_block_the_real_processing(
    storage: BaseStorage, reader: FakeFeedReader, outbox: FakeEmailSender, closed: date
) -> None:
    service = make_service(storage, reader, outbox)
    asyncio.run(service.process(closed, ProcessingTrigger.MANUAL, dry_run=True))

    run = asyncio.run(service.process_closed_edition(ProcessingTrigger.RECOVERY))

    assert run is not None and run.status == ProcessingStatus.COMPLETED
    assert [email.to_address for email in outbox.sent] == [EMAIL]


def test_interrupted_run_is_marked_failed(
    storage: BaseStorage, reader: FakeFeedReader, outbox: FakeEmailSender, closed: date
) -> None:
    repository = ProcessingRunRepository(storage)
    stale = ProcessingRun(edition=closed, trigger=ProcessingTrigger.SCHEDULED, started_at=utc_now())
    repository.add(stale)  # Quedó "running" porque el proceso se cortó.
    service = make_service(storage, reader, outbox)

    run = asyncio.run(service.process_closed_edition(ProcessingTrigger.RECOVERY))

    assert run is not None and run.status == ProcessingStatus.COMPLETED
    old = next(item for item in repository.list_by_edition(closed) if item.id == stale.id)
    assert old.status == ProcessingStatus.FAILED
    assert old.error == INTERRUPTED


# ----------------------------------------------------------------- retención


def test_old_records_are_pruned(
    storage: BaseStorage, reader: FakeFeedReader, outbox: FakeEmailSender, closed: date
) -> None:
    old = closed - timedelta(days=60)
    runs = ProcessingRunRepository(storage)
    runs.add(
        ProcessingRun(
            edition=old,
            trigger=ProcessingTrigger.SCHEDULED,
            status=ProcessingStatus.COMPLETED,
            started_at=utc_now(),
        )
    )
    deliveries = DeliveryRepository(storage)
    deliveries.replace_edition(
        old,
        [
            Delivery(
                edition=old,
                user_id="antiguo",
                email="antiguo@example.com",
                status=DeliveryStatus.SENT,
                created_at=utc_now(),
            )
        ],
    )
    service = make_service(storage, reader, outbox)

    asyncio.run(service.process(closed, ProcessingTrigger.SCHEDULED))

    assert runs.list_by_edition(old) == []
    assert deliveries.list_by_edition(old) == []
    assert len(runs.list_by_edition(closed)) == 1
