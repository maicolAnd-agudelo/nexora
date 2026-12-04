"""Pruebas de integración de la recolección RSS (sin acceso a internet)."""

from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from nexora.core.config import get_settings
from nexora.core.editions import EditionWindow, current_edition, edition_window
from nexora.infrastructure.feeds import FeedEntry, FeedFetchError
from nexora.main import app
from nexora.modules.scraping.dependencies import get_feed_reader

DEPORTES_URL = "https://medio.test/rss/deportes.xml"
PORTADA_URL = "https://medio.test/rss/portada.xml"
HTML_SELECTORS = {"item": "article", "title": "h2", "link": "a", "date": "time"}


class FakeFeedReader:
    """Reemplaza al lector real: devuelve respuestas preparadas por cada prueba."""

    def __init__(self) -> None:
        self.responses: dict[str, list[FeedEntry] | FeedFetchError] = {}
        self.requested: list[str] = []

    async def read(self, url: str) -> list[FeedEntry]:
        self.requested.append(url)
        response = self.responses.get(url, [])
        if isinstance(response, FeedFetchError):
            raise response
        return response


@pytest.fixture
def reader(client: TestClient) -> FakeFeedReader:
    fake = FakeFeedReader()
    app.dependency_overrides[get_feed_reader] = lambda: fake
    return fake


@pytest.fixture
def window() -> tuple[date, EditionWindow]:
    settings = get_settings()
    edition = current_edition(settings)
    return edition, edition_window(settings, edition)


def entry(
    title: str | None = "Noticia",
    link: str | None = "https://medio.test/nota-1",
    published_at: Any = None,
) -> FeedEntry:
    return FeedEntry(title=title, link=link, description="Resumen", published_at=published_at)


def create_source(client: TestClient, feeds: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    payload = {"name": "Medio", "type": "rss", "feeds": feeds, **extra}
    response = client.post("/sources", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def collect(client: TestClient) -> dict[str, Any]:
    response = client.post("/scraping/collect")
    assert response.status_code == 200, response.text
    return response.json()


# ---------------------------------------------------------------- recolección


def test_collect_saves_articles_of_current_edition(
    client: TestClient, reader: FakeFeedReader, window: tuple[date, EditionWindow]
) -> None:
    edition, win = window
    create_source(client, [{"url": DEPORTES_URL, "section": "Deportes"}])
    reader.responses[DEPORTES_URL] = [
        entry(
            title="Primera",
            link="https://medio.test/nota-1",
            published_at=win.start + timedelta(hours=1),
        ),
        entry(
            title="Segunda",
            link="https://medio.test/nota-2",
            published_at=win.start + timedelta(hours=2),
        ),
    ]

    run = collect(client)

    assert run["status"] == "success"
    assert run["edition"] == edition.isoformat()
    [feed] = run["feeds"]
    assert (feed["found"], feed["new"], feed["duplicates"]) == (2, 2, 0)

    articles = client.get("/articles").json()
    assert [article["title"] for article in articles] == ["Segunda", "Primera"]
    assert all(article["sections"] == ["Deportes"] for article in articles)
    assert all(article["source_name"] == "Medio" for article in articles)


def test_collect_discards_invalid_undated_and_out_of_window_entries(
    client: TestClient, reader: FakeFeedReader, window: tuple[date, EditionWindow]
) -> None:
    _, win = window
    create_source(client, [{"url": DEPORTES_URL}])
    reader.responses[DEPORTES_URL] = [
        entry(link="https://medio.test/ok", published_at=win.start + timedelta(hours=1)),
        entry(link="https://medio.test/sin-fecha", published_at=None),
        entry(link="https://medio.test/antes", published_at=win.start - timedelta(minutes=1)),
        entry(link="https://medio.test/al-cierre", published_at=win.end),
        entry(link=None, published_at=win.start + timedelta(hours=1)),
    ]

    [feed] = collect(client)["feeds"]

    assert feed["found"] == 5
    assert feed["new"] == 1
    assert feed["discarded"] == {"no_date": 1, "out_of_window": 2, "invalid": 1}


def test_second_collection_does_not_duplicate(
    client: TestClient, reader: FakeFeedReader, window: tuple[date, EditionWindow]
) -> None:
    _, win = window
    create_source(client, [{"url": DEPORTES_URL}])
    reader.responses[DEPORTES_URL] = [
        entry(link="https://medio.test/nota-1", published_at=win.start + timedelta(hours=1)),
        entry(link="https://medio.test/nota-2", published_at=win.start + timedelta(hours=2)),
    ]

    collect(client)
    [feed] = collect(client)["feeds"]

    assert (feed["new"], feed["duplicates"]) == (0, 2)
    assert len(client.get("/articles").json()) == 2


def test_same_article_in_two_feeds_merges_sections(
    client: TestClient, reader: FakeFeedReader, window: tuple[date, EditionWindow]
) -> None:
    _, win = window
    published = win.start + timedelta(hours=1)
    create_source(
        client,
        [{"url": DEPORTES_URL, "section": "Deportes"}, {"url": PORTADA_URL, "section": "Portada"}],
    )
    reader.responses[DEPORTES_URL] = [
        entry(link="https://medio.test/nota-1", published_at=published)
    ]
    reader.responses[PORTADA_URL] = [
        entry(link="https://medio.test/nota-1?utm_source=rss", published_at=published)
    ]

    collect(client)

    [article] = client.get("/articles").json()
    assert article["url"] == "https://medio.test/nota-1"
    assert article["sections"] == ["Deportes", "Portada"]


def test_feed_error_marks_run_as_partial(
    client: TestClient, reader: FakeFeedReader, window: tuple[date, EditionWindow]
) -> None:
    _, win = window
    create_source(client, [{"url": DEPORTES_URL}, {"url": PORTADA_URL}])
    reader.responses[DEPORTES_URL] = [entry(published_at=win.start + timedelta(hours=1))]
    reader.responses[PORTADA_URL] = FeedFetchError("Tiempo de espera agotado.")

    run = collect(client)

    assert run["status"] == "partial"
    statuses = {feed["feed_url"]: (feed["status"], feed["error"]) for feed in run["feeds"]}
    assert statuses[DEPORTES_URL] == ("ok", None)
    assert statuses[PORTADA_URL] == ("error", "Tiempo de espera agotado.")
    assert len(client.get("/articles").json()) == 1


def test_all_feeds_failing_marks_run_as_failed(client: TestClient, reader: FakeFeedReader) -> None:
    create_source(client, [{"url": DEPORTES_URL}])
    reader.responses[DEPORTES_URL] = FeedFetchError("HTTP 500")

    assert collect(client)["status"] == "failed"


def test_disabled_feeds_are_skipped(client: TestClient, reader: FakeFeedReader) -> None:
    source = create_source(client, [{"url": DEPORTES_URL}, {"url": PORTADA_URL}])
    portada_id = source["feeds"][1]["id"]
    client.post(f"/sources/{source['id']}/feeds/{portada_id}/disable")

    run = collect(client)

    assert reader.requested == [DEPORTES_URL]
    assert [feed["feed_url"] for feed in run["feeds"]] == [DEPORTES_URL]


def test_runs_are_listed_newest_first(client: TestClient, reader: FakeFeedReader) -> None:
    create_source(client, [{"url": DEPORTES_URL}])

    first = collect(client)
    second = collect(client)

    runs = client.get("/scraping/runs").json()
    assert [run["id"] for run in runs] == [second["id"], first["id"]]


def test_articles_of_another_edition_are_empty(
    client: TestClient, reader: FakeFeedReader, window: tuple[date, EditionWindow]
) -> None:
    _, win = window
    create_source(client, [{"url": DEPORTES_URL}])
    reader.responses[DEPORTES_URL] = [entry(published_at=win.start + timedelta(hours=1))]
    collect(client)

    assert client.get("/articles", params={"edition": "2020-01-01"}).json() == []


# --------------------------------------------------------------- vista previa


def test_preview_shows_decisions_without_saving(
    client: TestClient, reader: FakeFeedReader, window: tuple[date, EditionWindow]
) -> None:
    edition, win = window
    source = create_source(client, [{"url": DEPORTES_URL, "section": "Deportes"}])
    reader.responses[DEPORTES_URL] = [
        entry(
            link="https://medio.test/ok?utm_source=rss", published_at=win.start + timedelta(hours=1)
        ),
        entry(link="https://medio.test/sin-fecha", published_at=None),
    ]

    response = client.post(f"/sources/{source['id']}/preview")

    assert response.status_code == 200
    preview = response.json()
    assert preview["edition"] == edition.isoformat()
    accepted, rejected = preview["feeds"][0]["items"]
    assert accepted["accepted"] is True
    assert accepted["url"] == "https://medio.test/ok"
    assert rejected["accepted"] is False
    assert rejected["discard_reason"] == "no_date"
    assert client.get("/articles").json() == []


def test_preview_of_html_source_is_rejected(client: TestClient, reader: FakeFeedReader) -> None:
    source = create_source(
        client, [{"url": DEPORTES_URL}], type="html", html_selectors=HTML_SELECTORS
    )

    assert client.post(f"/sources/{source['id']}/preview").status_code == 422
