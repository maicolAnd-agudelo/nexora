"""Pruebas de integración de la API de fuentes."""

from datetime import datetime
from typing import Any

from fastapi.testclient import TestClient

DEPORTES_URL = "https://www.eltiempo.com/rss/deportes.xml"
ECONOMIA_URL = "https://www.eltiempo.com/rss/economia.xml"
HTML_SELECTORS = {"item": "article", "title": "h2", "link": "a", "date": "time"}


def rss_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "name": "El Tiempo",
        "type": "rss",
        "feeds": [{"url": DEPORTES_URL, "section": "Deportes"}],
    }
    payload.update(overrides)
    return payload


def create_source(client: TestClient, **overrides: Any) -> dict[str, Any]:
    response = client.post("/sources", json=rss_payload(**overrides))
    assert response.status_code == 201, response.text
    return response.json()


# ------------------------------------------------------------------ creación


def test_create_rss_source(client: TestClient) -> None:
    source = create_source(client)

    assert source["name"] == "El Tiempo"
    assert source["type"] == "rss"
    assert source["enabled"] is True
    assert source["html_selectors"] is None

    [feed] = source["feeds"]
    assert feed["id"]
    assert feed["url"] == DEPORTES_URL
    assert feed["section"] == "Deportes"
    assert feed["enabled"] is True


def test_create_html_source(client: TestClient) -> None:
    source = create_source(client, type="html", html_selectors=HTML_SELECTORS)

    assert source["type"] == "html"
    assert source["html_selectors"] == {**HTML_SELECTORS, "description": None}


def test_html_source_requires_selectors(client: TestClient) -> None:
    response = client.post("/sources", json=rss_payload(type="html"))
    assert response.status_code == 422


def test_html_selectors_require_date(client: TestClient) -> None:
    selectors = {key: value for key, value in HTML_SELECTORS.items() if key != "date"}
    response = client.post("/sources", json=rss_payload(type="html", html_selectors=selectors))
    assert response.status_code == 422


def test_rss_source_rejects_selectors(client: TestClient) -> None:
    response = client.post("/sources", json=rss_payload(html_selectors=HTML_SELECTORS))
    assert response.status_code == 422


def test_invalid_feed_url_is_rejected(client: TestClient) -> None:
    response = client.post("/sources", json=rss_payload(feeds=[{"url": "no-es-una-url"}]))
    assert response.status_code == 422


def test_unknown_fields_are_rejected(client: TestClient) -> None:
    response = client.post("/sources", json=rss_payload(sectoin="Deportes"))
    assert response.status_code == 422


def test_duplicate_name_is_conflict(client: TestClient) -> None:
    create_source(client)

    response = client.post(
        "/sources", json=rss_payload(name="el tiempo", feeds=[{"url": ECONOMIA_URL}])
    )
    assert response.status_code == 409


def test_duplicate_feed_url_across_sources_is_conflict(client: TestClient) -> None:
    create_source(client)

    response = client.post("/sources", json=rss_payload(name="Otro medio"))
    assert response.status_code == 409


def test_duplicate_feed_url_in_same_payload_is_conflict(client: TestClient) -> None:
    feeds = [{"url": DEPORTES_URL}, {"url": DEPORTES_URL}]
    response = client.post("/sources", json=rss_payload(feeds=feeds))
    assert response.status_code == 409


# ------------------------------------------------------------------- lectura


def test_list_and_get_sources(client: TestClient) -> None:
    created = create_source(client)

    assert [source["id"] for source in client.get("/sources").json()] == [created["id"]]
    assert client.get(f"/sources/{created['id']}").json() == created


def test_get_missing_source_returns_404(client: TestClient) -> None:
    assert client.get("/sources/no-existe").status_code == 404


# ------------------------------------------------------------- actualización


def test_update_source_name(client: TestClient) -> None:
    created = create_source(client)

    response = client.patch(f"/sources/{created['id']}", json={"name": "EL TIEMPO"})

    assert response.status_code == 200
    updated = response.json()
    assert updated["name"] == "EL TIEMPO"
    assert datetime.fromisoformat(updated["updated_at"]) > datetime.fromisoformat(
        created["updated_at"]
    )


def test_update_cannot_change_type(client: TestClient) -> None:
    created = create_source(client)

    response = client.patch(f"/sources/{created['id']}", json={"type": "html"})
    assert response.status_code == 422


def test_update_cannot_remove_selectors_from_html_source(client: TestClient) -> None:
    created = create_source(client, type="html", html_selectors=HTML_SELECTORS)

    response = client.patch(f"/sources/{created['id']}", json={"html_selectors": None})

    assert response.status_code == 422
    assert client.get(f"/sources/{created['id']}").json()["html_selectors"] is not None


def test_name_cannot_be_null(client: TestClient) -> None:
    created = create_source(client)

    response = client.patch(f"/sources/{created['id']}", json={"name": None})
    assert response.status_code == 422


def test_disable_and_enable_source(client: TestClient) -> None:
    created = create_source(client)

    disabled = client.post(f"/sources/{created['id']}/disable").json()
    assert disabled["enabled"] is False

    enabled = client.post(f"/sources/{created['id']}/enable").json()
    assert enabled["enabled"] is True


def test_delete_source(client: TestClient) -> None:
    created = create_source(client)

    assert client.delete(f"/sources/{created['id']}").status_code == 204
    assert client.get(f"/sources/{created['id']}").status_code == 404


# --------------------------------------------------------------------- feeds


def test_add_feed(client: TestClient) -> None:
    created = create_source(client)

    response = client.post(
        f"/sources/{created['id']}/feeds", json={"url": ECONOMIA_URL, "section": "Economía"}
    )

    assert response.status_code == 201
    sections = [feed["section"] for feed in response.json()["feeds"]]
    assert sections == ["Deportes", "Economía"]


def test_add_feed_with_registered_url_is_conflict(client: TestClient) -> None:
    created = create_source(client)

    response = client.post(f"/sources/{created['id']}/feeds", json={"url": DEPORTES_URL})
    assert response.status_code == 409


def test_update_feed_section(client: TestClient) -> None:
    created = create_source(client)
    feed_id = created["feeds"][0]["id"]

    response = client.patch(
        f"/sources/{created['id']}/feeds/{feed_id}", json={"section": "Fútbol"}
    )

    assert response.status_code == 200
    assert response.json()["feeds"][0]["section"] == "Fútbol"


def test_disable_and_enable_feed(client: TestClient) -> None:
    created = create_source(client)
    base = f"/sources/{created['id']}/feeds/{created['feeds'][0]['id']}"

    assert client.post(f"{base}/disable").json()["feeds"][0]["enabled"] is False
    assert client.post(f"{base}/enable").json()["feeds"][0]["enabled"] is True


def test_delete_feed(client: TestClient) -> None:
    created = create_source(client)
    feed_id = created["feeds"][0]["id"]

    response = client.delete(f"/sources/{created['id']}/feeds/{feed_id}")

    assert response.status_code == 200
    assert response.json()["feeds"] == []


def test_feed_not_found_returns_404(client: TestClient) -> None:
    created = create_source(client)

    response = client.patch(
        f"/sources/{created['id']}/feeds/no-existe", json={"section": "X"}
    )
    assert response.status_code == 404