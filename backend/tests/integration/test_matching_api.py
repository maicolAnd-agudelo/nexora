"""Pruebas de integración de /matching/test con un embebedor falso."""

from collections.abc import Callable
from datetime import date

import pytest
from fastapi.testclient import TestClient

from nexora.core.config import get_settings
from nexora.infrastructure.persistence import Collection, JSONStorage

TENIS = "Final de tenis en Wimbledon"
FUTBOL = "Clasico de futbol en Bogota"
ECONOMIA = "La economia crece este año"


@pytest.fixture
def edition(fake_embedder: object, seed_articles: Callable[..., date]) -> date:
    return seed_articles(TENIS, FUTBOL, ECONOMIA)


def run_test(client: TestClient, **payload: object) -> dict:
    response = client.post("/matching/test", json=payload)
    assert response.status_code == 200, response.text
    return response.json()


def test_results_are_sorted_by_similarity(client: TestClient, edition: date) -> None:
    body = run_test(client, keyword="tenis")

    assert body["results"][0]["title"] == TENIS
    similarities = [item["similarity"] for item in body["results"]]
    assert similarities == sorted(similarities, reverse=True)


def test_scores_use_the_model_calibration(client: TestClient, edition: date) -> None:
    results = {item["title"]: item for item in run_test(client, keyword="futbol")["results"]}

    # Similitud 0,5 ≥ techo calibrado (0,50) → 100; sin relación → 0.
    assert results[FUTBOL]["semantic_score"] == 100.0
    assert results[ECONOMIA]["semantic_score"] == 0.0


def test_literal_match_is_reported_and_scores_100(client: TestClient, edition: date) -> None:
    results = {item["title"]: item for item in run_test(client, keyword="Wimbledon")["results"]}

    assert results[TENIS]["literal_match"] is True
    assert results[TENIS]["semantic_score"] == 0.0
    assert results[TENIS]["score"] == 100.0
    assert results[FUTBOL]["literal_match"] is False


def test_limit_restricts_results_but_not_total(client: TestClient, edition: date) -> None:
    body = run_test(client, keyword="tenis", limit=1)

    assert len(body["results"]) == 1
    assert body["total_articles"] == 3


def test_stats_describe_the_whole_edition(client: TestClient, edition: date) -> None:
    body = run_test(client, keyword="tenis", limit=1)

    stats = body["stats"]
    assert stats["maximum"] == body["results"][0]["similarity"]
    assert stats["minimum"] <= stats["median"] <= stats["p90"] <= stats["maximum"]


def test_default_model_is_reported(client: TestClient, edition: date) -> None:
    assert run_test(client, keyword="tenis")["model"] == get_settings().embeddings_model


def test_empty_edition_returns_no_results(client: TestClient, edition: date) -> None:
    body = run_test(client, keyword="tenis", edition="2020-01-01")

    assert body["total_articles"] == 0
    assert body["stats"] is None
    assert body["results"] == []


def test_unsupported_model_is_rejected(client: TestClient, edition: date) -> None:
    response = client.post("/matching/test", json={"keyword": "tenis", "model": "otro/modelo"})
    assert response.status_code == 422


def test_does_not_store_anything(client: TestClient, storage: JSONStorage, edition: date) -> None:
    run_test(client, keyword="tenis")

    assert storage.list_all(Collection.KEYWORD_SCORES) == []
    assert storage.list_all(Collection.MATCHES) == []
