"""Pruebas de integración de la API de usuarios."""

from typing import Any

from fastapi.testclient import TestClient

from nexora.core.security import verify_password
from nexora.infrastructure.persistence import Collection, JSONStorage

PASSWORD = "contraseña-segura-123"
NEW_PASSWORD = "otra-contraseña-segura-456"
SUBSCRIPTION = {
    "keywords": ["fútbol", "tecnología"],
    "exact_keywords": [],
    "threshold": 70,
    "mode": "semantic",
}


def create_admin(
    client: TestClient, email: str = "admin@example.com", **extra: Any
) -> dict[str, Any]:
    payload = {"name": "Admin", "email": email, "role": "admin", "password": PASSWORD, **extra}
    response = client.post("/users", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def create_subscriber(
    client: TestClient, email: str = "lector@example.com", **extra: Any
) -> dict[str, Any]:
    payload = {
        "name": "Lector",
        "email": email,
        "role": "subscriber",
        "subscription": SUBSCRIPTION,
        **extra,
    }
    response = client.post("/users", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def stored(storage: JSONStorage, user_id: str) -> dict[str, Any]:
    return storage.get(Collection.USERS, user_id)


# ------------------------------------------------------------------ creación


def test_create_admin_never_exposes_password(client: TestClient) -> None:
    admin = create_admin(client)

    assert admin["role"] == "admin"
    assert admin["enabled"] is True
    assert admin["subscription"] is None
    assert "password" not in admin
    assert "password_hash" not in admin


def test_password_is_stored_hashed(client: TestClient, storage: JSONStorage) -> None:
    admin = create_admin(client)

    password_hash = stored(storage, admin["id"])["password_hash"]
    assert password_hash.startswith("$argon2id$")
    assert verify_password(PASSWORD, password_hash)


def test_create_subscriber(client: TestClient) -> None:
    subscriber = create_subscriber(client)

    assert subscriber["role"] == "subscriber"
    assert subscriber["subscription"] == SUBSCRIPTION


def test_admin_requires_password(client: TestClient) -> None:
    payload = {"name": "Admin", "email": "admin@example.com", "role": "admin"}
    assert client.post("/users", json=payload).status_code == 422


def test_short_password_is_rejected(client: TestClient) -> None:
    payload = {"name": "Admin", "email": "admin@example.com", "role": "admin", "password": "corta"}
    assert client.post("/users", json=payload).status_code == 422


def test_subscriber_cannot_have_password(client: TestClient) -> None:
    payload = {
        "name": "Lector",
        "email": "lector@example.com",
        "role": "subscriber",
        "password": PASSWORD,
        "subscription": SUBSCRIPTION,
    }
    assert client.post("/users", json=payload).status_code == 422


def test_subscriber_requires_subscription(client: TestClient) -> None:
    payload = {"name": "Lector", "email": "lector@example.com", "role": "subscriber"}
    assert client.post("/users", json=payload).status_code == 422


def test_invalid_email_is_rejected(client: TestClient) -> None:
    payload = {"name": "Admin", "email": "no-es-un-correo", "role": "admin", "password": PASSWORD}
    assert client.post("/users", json=payload).status_code == 422


def test_email_is_lowercased_and_unique(client: TestClient) -> None:
    admin = create_admin(client, email="Admin@Example.com")
    assert admin["email"] == "admin@example.com"

    payload = {"name": "Otro", "email": "ADMIN@example.com", "role": "admin", "password": PASSWORD}
    assert client.post("/users", json=payload).status_code == 409


def test_keywords_are_deduplicated(client: TestClient) -> None:
    subscription = {**SUBSCRIPTION, "keywords": ["Fútbol", " fútbol ", "Tenis"]}
    subscriber = create_subscriber(client, subscription=subscription)

    assert subscriber["subscription"]["keywords"] == ["Fútbol", "Tenis"]


def test_threshold_must_be_between_1_and_100(client: TestClient) -> None:
    for threshold in (0, 101):
        payload = {
            "name": "Lector",
            "email": "lector@example.com",
            "role": "subscriber",
            "subscription": {**SUBSCRIPTION, "threshold": threshold},
        }
        assert client.post("/users", json=payload).status_code == 422


# -------------------------------------------------------------------- lectura


def test_list_users_filters_by_role(client: TestClient) -> None:
    create_admin(client)
    create_subscriber(client)

    assert len(client.get("/users").json()) == 2
    subscribers = client.get("/users", params={"role": "subscriber"}).json()
    assert [user["role"] for user in subscribers] == ["subscriber"]


def test_get_missing_user_returns_404(client: TestClient) -> None:
    assert client.get("/users/no-existe").status_code == 404


# -------------------------------------------------------------- actualización


def test_update_user_email(client: TestClient) -> None:
    admin = create_admin(client)

    response = client.patch(f"/users/{admin['id']}", json={"email": "Nuevo@Example.com"})

    assert response.status_code == 200
    assert response.json()["email"] == "nuevo@example.com"


def test_update_email_to_existing_is_conflict(client: TestClient) -> None:
    admin = create_admin(client)
    create_subscriber(client)

    response = client.patch(f"/users/{admin['id']}", json={"email": "lector@example.com"})
    assert response.status_code == 409


def test_role_cannot_be_changed_with_patch(client: TestClient) -> None:
    subscriber = create_subscriber(client)

    response = client.patch(f"/users/{subscriber['id']}", json={"role": "admin"})
    assert response.status_code == 422


# ---------------------------------------------------------------- suscripción


def test_admin_can_add_a_subscription(client: TestClient) -> None:
    admin = create_admin(client)

    response = client.put(f"/users/{admin['id']}/subscription", json=SUBSCRIPTION)

    assert response.status_code == 200
    assert response.json()["subscription"] == SUBSCRIPTION


def test_patch_subscription_changes_only_given_fields(client: TestClient) -> None:
    subscriber = create_subscriber(client)

    response = client.patch(f"/users/{subscriber['id']}/subscription", json={"threshold": 85})

    assert response.status_code == 200
    assert response.json()["subscription"] == {**SUBSCRIPTION, "threshold": 85}


def test_patch_subscription_without_one_returns_404(client: TestClient) -> None:
    admin = create_admin(client)

    response = client.patch(f"/users/{admin['id']}/subscription", json={"threshold": 85})
    assert response.status_code == 404


def test_admin_can_remove_subscription(client: TestClient) -> None:
    admin = create_admin(client, subscription=SUBSCRIPTION)

    response = client.delete(f"/users/{admin['id']}/subscription")

    assert response.status_code == 200
    assert response.json()["subscription"] is None


def test_subscriber_cannot_remove_subscription(client: TestClient) -> None:
    subscriber = create_subscriber(client)

    response = client.delete(f"/users/{subscriber['id']}/subscription")
    assert response.status_code == 422


# ----------------------------------------------------------- promote y demote


def test_promote_subscriber_to_admin(client: TestClient, storage: JSONStorage) -> None:
    subscriber = create_subscriber(client)

    response = client.post(f"/users/{subscriber['id']}/promote", json={"password": PASSWORD})

    assert response.status_code == 200
    assert response.json()["role"] == "admin"
    assert response.json()["subscription"] == SUBSCRIPTION
    assert verify_password(PASSWORD, stored(storage, subscriber["id"])["password_hash"])


def test_promote_requires_password(client: TestClient) -> None:
    subscriber = create_subscriber(client)

    assert client.post(f"/users/{subscriber['id']}/promote", json={}).status_code == 422


def test_demote_admin_to_subscriber(client: TestClient, storage: JSONStorage) -> None:
    create_admin(client, email="principal@example.com")
    other = create_admin(client, email="otro@example.com", subscription=SUBSCRIPTION)

    response = client.post(f"/users/{other['id']}/demote")

    assert response.status_code == 200
    assert response.json()["role"] == "subscriber"
    assert stored(storage, other["id"])["password_hash"] is None


def test_demote_requires_subscription(client: TestClient) -> None:
    create_admin(client, email="principal@example.com")
    other = create_admin(client, email="otro@example.com")

    assert client.post(f"/users/{other['id']}/demote").status_code == 422


# ------------------------------------------------------ último administrador


def test_cannot_delete_last_admin(client: TestClient) -> None:
    admin = create_admin(client)
    assert client.delete(f"/users/{admin['id']}").status_code == 409


def test_cannot_disable_last_admin(client: TestClient) -> None:
    admin = create_admin(client)
    assert client.post(f"/users/{admin['id']}/disable").status_code == 409


def test_cannot_demote_last_admin(client: TestClient) -> None:
    admin = create_admin(client, subscription=SUBSCRIPTION)
    assert client.post(f"/users/{admin['id']}/demote").status_code == 409


def test_admin_can_be_deleted_when_another_is_active(client: TestClient) -> None:
    create_admin(client, email="principal@example.com")
    other = create_admin(client, email="otro@example.com")

    assert client.delete(f"/users/{other['id']}").status_code == 204
    assert client.get(f"/users/{other['id']}").status_code == 404


def test_disabled_admin_does_not_count_as_active(client: TestClient) -> None:
    principal = create_admin(client, email="principal@example.com")
    other = create_admin(client, email="otro@example.com")
    client.post(f"/users/{other['id']}/disable")

    assert client.delete(f"/users/{principal['id']}").status_code == 409


# ------------------------------------------------------------------ contraseña


def test_change_password(client: TestClient, storage: JSONStorage) -> None:
    admin = create_admin(client)

    response = client.post(f"/users/{admin['id']}/password", json={"password": NEW_PASSWORD})

    assert response.status_code == 200
    password_hash = stored(storage, admin["id"])["password_hash"]
    assert verify_password(NEW_PASSWORD, password_hash)
    assert not verify_password(PASSWORD, password_hash)


def test_subscriber_has_no_password_to_change(client: TestClient) -> None:
    subscriber = create_subscriber(client)

    response = client.post(f"/users/{subscriber['id']}/password", json={"password": NEW_PASSWORD})
    assert response.status_code == 422
