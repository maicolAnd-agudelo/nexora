"""Pruebas de las palabras clave exactas en el cálculo de coincidencias."""

from collections.abc import Callable
from datetime import date
from typing import Any

import pytest
from fastapi.testclient import TestClient

TENIS = "Final de tenis en Wimbledon"
FUTBOL = "Clasico de futbol en Bogota"
PETRO = "Gobierno de Petro presenta reforma"


@pytest.fixture
def edition(fake_embedder: object, seed_articles: Callable[..., date]) -> date:
    return seed_articles(TENIS, FUTBOL, PETRO)


def create_subscriber(
    client: TestClient,
    keywords: list[str] | None = None,
    exact_keywords: list[str] | None = None,
    threshold: int = 70,
) -> dict[str, Any]:
    payload = {
        "name": "Lector",
        "email": "lector@example.com",
        "role": "subscriber",
        "subscription": {
            "keywords": keywords or [],
            "exact_keywords": exact_keywords or [],
            "threshold": threshold,
            "mode": "semantic",
        },
    }
    response = client.post("/users", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def matches_of(client: TestClient, user_id: str) -> list[dict[str, Any]]:
    client.post("/matching/run")
    return client.get("/matching/matches", params={"user_id": user_id}).json()


def test_exact_keyword_matches_literally(client: TestClient, edition: date) -> None:
    user = create_subscriber(client, exact_keywords=["Petro"])

    [match] = matches_of(client, user["id"])

    assert match["title"] == PETRO
    assert match["keyword_type"] == "exact"
    assert match["literal_match"] is True
    assert match["semantic_score"] is None
    assert match["score"] == 100.0


def test_exact_keyword_ignores_semantic_similarity(client: TestClient, edition: date) -> None:
    # Como tema, "tenis futbol" alcanzaría ≈ 74 con los titulares de tenis y fútbol.
    # Como nombre exacto no coincide, porque la frase no aparece literalmente.
    user = create_subscriber(client, exact_keywords=["tenis futbol"])

    assert matches_of(client, user["id"]) == []


def test_threshold_does_not_apply_to_exact_keywords(client: TestClient, edition: date) -> None:
    user = create_subscriber(client, exact_keywords=["Bogota"], threshold=100)

    [match] = matches_of(client, user["id"])
    assert match["title"] == FUTBOL


def test_topic_matches_explain_their_score(client: TestClient, edition: date) -> None:
    # "tenis futbol" comparte un término con cada titular deportivo: ≈ 73,7 en ambos,
    # sin coincidencia literal porque la frase completa no aparece en ninguno.
    user = create_subscriber(client, keywords=["tenis futbol"])

    matches = matches_of(client, user["id"])

    assert {match["title"] for match in matches} == {TENIS, FUTBOL}
    for match in matches:
        assert match["keyword_type"] == "topic"
        assert match["literal_match"] is False
        assert match["semantic_score"] == pytest.approx(73.7, abs=0.1)
        assert match["score"] == match["semantic_score"]


def test_keywords_without_news_include_both_lists(client: TestClient, edition: date) -> None:
    create_subscriber(client, keywords=["tenis", "natación"], exact_keywords=["Ecopetrol"])

    result = client.post("/matching/run").json()

    [summary] = result["users"]
    assert summary["keywords_without_news"] == ["natación", "Ecopetrol"]
