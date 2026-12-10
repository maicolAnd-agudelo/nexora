"""Pruebas de las dos listas de palabras clave de la suscripción."""

from typing import Any

from fastapi.testclient import TestClient


def subscription(**values: Any) -> dict[str, Any]:
    return {"threshold": 70, "mode": "semantic", **values}


def post_subscriber(client: TestClient, sub: dict[str, Any]) -> Any:
    payload = {
        "name": "Lector",
        "email": "lector@example.com",
        "role": "subscriber",
        "subscription": sub,
    }
    return client.post("/users", json=payload)


def test_exact_keywords_default_to_empty(client: TestClient) -> None:
    response = post_subscriber(client, subscription(keywords=["fútbol"]))

    assert response.status_code == 201
    assert response.json()["subscription"]["exact_keywords"] == []


def test_subscription_with_only_exact_keywords(client: TestClient) -> None:
    response = post_subscriber(client, subscription(exact_keywords=["Atlético Nacional"]))

    assert response.status_code == 201
    assert response.json()["subscription"]["keywords"] == []


def test_subscription_requires_at_least_one_keyword(client: TestClient) -> None:
    response = post_subscriber(client, subscription(keywords=[], exact_keywords=[]))
    assert response.status_code == 422


def test_same_keyword_cannot_be_in_both_lists(client: TestClient) -> None:
    response = post_subscriber(client, subscription(keywords=["Petro"], exact_keywords=["petro"]))
    assert response.status_code == 422


def test_patch_can_add_exact_keywords(client: TestClient) -> None:
    user = post_subscriber(client, subscription(keywords=["fútbol"])).json()

    response = client.patch(
        f"/users/{user['id']}/subscription",
        json={"exact_keywords": ["Atlético Nacional", "Nacional"]},
    )

    assert response.status_code == 200
    assert response.json()["subscription"]["exact_keywords"] == ["Atlético Nacional", "Nacional"]


def test_patch_cannot_leave_subscription_without_keywords(client: TestClient) -> None:
    user = post_subscriber(client, subscription(keywords=["fútbol"])).json()

    response = client.patch(f"/users/{user['id']}/subscription", json={"keywords": []})
    assert response.status_code == 422
