"""Pruebas de integración del cálculo de coincidencias (/matching/run y /matching/matches)."""

from collections.abc import Callable
from datetime import date
from typing import Any

import pytest
from fastapi.testclient import TestClient

from nexora.infrastructure.persistence import Collection, JSONStorage

TENIS = "Final de tenis en Wimbledon"
FUTBOL = "Clasico de futbol en Bogota"
ECONOMIA = "La economia crece este año"
PETRO = "Gobierno de Petro presenta reforma"


@pytest.fixture
def edition(fake_embedder: object, seed_articles: Callable[..., date]) -> date:
    return seed_articles(TENIS, FUTBOL, ECONOMIA, PETRO)


def create_subscriber(
    client: TestClient,
    email: str,
    keywords: list[str],
    threshold: int = 70,
    mode: str = "semantic",
) -> dict[str, Any]:
    payload = {
        "name": email.split("@")[0],
        "email": email,
        "role": "subscriber",
        "subscription": {"keywords": keywords, "threshold": threshold, "mode": mode},
    }
    response = client.post("/users", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def run(client: TestClient) -> dict[str, Any]:
    response = client.post("/matching/run")
    assert response.status_code == 200, response.text
    return response.json()


def titles_by_keyword(client: TestClient, user_id: str) -> dict[str, set[str]]:
    matches = client.get("/matching/matches", params={"user_id": user_id}).json()
    result: dict[str, set[str]] = {}
    for match in matches:
        result.setdefault(match["keyword"], set()).add(match["title"])
    return result


def summary_for(result: dict[str, Any], email: str) -> dict[str, Any]:
    return next(user for user in result["users"] if user["email"] == email)


# ------------------------------------------------------------------ coincidencias


def test_each_user_gets_matches_for_their_keywords(client: TestClient, edition: date) -> None:
    ana = create_subscriber(client, "ana@example.com", ["tenis", "economía"])
    luis = create_subscriber(client, "luis@example.com", ["Tenis", "fútbol"])

    result = run(client)

    assert result["matches"] == 4
    assert titles_by_keyword(client, ana["id"]) == {"tenis": {TENIS}, "economía": {ECONOMIA}}
    assert titles_by_keyword(client, luis["id"]) == {"Tenis": {TENIS}, "fútbol": {FUTBOL}}


def test_shared_keyword_is_scored_once(
    client: TestClient, storage: JSONStorage, edition: date
) -> None:
    create_subscriber(client, "ana@example.com", ["tenis"])
    create_subscriber(client, "luis@example.com", ["Tenis"])

    result = run(client)

    assert result["keywords"] == 1
    keywords = [score["keyword"] for score in storage.list_all(Collection.KEYWORD_SCORES)]
    assert keywords == ["tenis"]


def test_literal_match_gives_full_score(client: TestClient, edition: date) -> None:
    user = create_subscriber(client, "ana@example.com", ["Petro"])
    run(client)

    [match] = client.get("/matching/matches", params={"user_id": user["id"]}).json()
    assert match["title"] == PETRO
    assert match["score"] == 100.0


def test_threshold_is_applied_per_user(
    client: TestClient, fake_embedder: object, seed_articles: Callable[..., date]
) -> None:
    # La palabra clave tiene dos términos del vocabulario y el titular solo uno:
    # similitud ≈ 0,41 → score ≈ 73,7, sin coincidencia literal ("tenis futbol"
    # no aparece como frase en el titular).
    seed_articles("Final de tenis en Wimbledon")
    flexible = create_subscriber(client, "flexible@example.com", ["tenis futbol"], threshold=70)
    strict = create_subscriber(client, "estricto@example.com", ["tenis futbol"], threshold=80)

    result = run(client)

    assert summary_for(result, "flexible@example.com")["matches"] == 1
    assert summary_for(result, "estricto@example.com")["matches"] == 0
    assert titles_by_keyword(client, flexible["id"]) == {
        "tenis futbol": {"Final de tenis en Wimbledon"}
    }
    assert titles_by_keyword(client, strict["id"]) == {}


def test_ai_mode_and_disabled_users_are_ignored(client: TestClient, edition: date) -> None:
    create_subscriber(client, "ia@example.com", ["tenis"], mode="ai")
    paused = create_subscriber(client, "pausado@example.com", ["tenis"])
    client.post(f"/users/{paused['id']}/disable")

    result = run(client)

    assert result["users"] == []
    assert result["matches"] == 0


def test_keywords_without_news_are_reported(client: TestClient, edition: date) -> None:
    create_subscriber(client, "ana@example.com", ["tenis", "natación"])

    summary = summary_for(run(client), "ana@example.com")

    assert summary["matches"] == 1
    assert summary["keywords_without_news"] == ["natación"]


def test_run_without_articles(client: TestClient, fake_embedder: object) -> None:
    create_subscriber(client, "ana@example.com", ["tenis", "fútbol"])

    result = run(client)

    assert result["articles"] == 0
    assert result["matches"] == 0
    assert summary_for(result, "ana@example.com")["keywords_without_news"] == ["tenis", "fútbol"]


# --------------------------------------------------------------------- persistencia


def test_rerun_replaces_previous_matches(client: TestClient, edition: date) -> None:
    user = create_subscriber(client, "ana@example.com", ["tenis", "economía"])

    run(client)
    run(client)

    matches = client.get("/matching/matches", params={"user_id": user["id"]}).json()
    assert len(matches) == 2


def test_results_of_other_modes_are_preserved(
    client: TestClient, storage: JSONStorage, edition: date
) -> None:
    storage.insert(
        Collection.MATCHES,
        {
            "id": "coincidencia-ia",
            "edition": edition.isoformat(),
            "mode": "ai",
            "user_id": "otro-usuario",
            "keyword": "tenis",
            "article_id": "otro-articulo",
            "score": 90.0,
            "created_at": "2026-12-09T12:00:00Z",
        },
    )
    create_subscriber(client, "ana@example.com", ["tenis"])

    run(client)

    ids = [match["id"] for match in storage.list_all(Collection.MATCHES)]
    assert "coincidencia-ia" in ids


def test_matches_include_article_details(client: TestClient, edition: date) -> None:
    user = create_subscriber(client, "ana@example.com", ["tenis"])
    run(client)

    [match] = client.get("/matching/matches", params={"user_id": user["id"]}).json()

    assert match["title"] == TENIS
    assert match["source_name"] == "Medio"
    assert match["url"].startswith("https://medio.example.com/")
    assert match["keyword"] == "tenis"
