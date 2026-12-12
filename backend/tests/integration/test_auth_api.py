"""Pruebas de la autenticación con la API real (sin el administrador de prueba)."""

from typing import Any

from fastapi.testclient import TestClient

from nexora.core.enums import SubscriptionMode, UserRole
from nexora.infrastructure.persistence import BaseStorage
from nexora.modules.users.models import Subscription, User
from nexora.modules.users.repository import UserRepository
from nexora.modules.users.schemas import PasswordChange, UserCreate
from nexora.modules.users.service import UserService

PASSWORD = "contraseña-segura-2026"
NEW_PASSWORD = "otra-contraseña-2027"
INVALID_CREDENTIALS = "Correo o contraseña incorrectos."


def users(storage: BaseStorage) -> UserService:
    return UserService(UserRepository(storage))


def create_admin(storage: BaseStorage, email: str = "jefa@example.com") -> User:
    return users(storage).create_user(
        UserCreate(name="Jefa", email=email, role=UserRole.ADMIN, password=PASSWORD)
    )


def login(client: TestClient, email: str, password: str = PASSWORD) -> Any:
    return client.post("/auth/login", data={"username": email, "password": password})


def token_for(client: TestClient, email: str, password: str = PASSWORD) -> str:
    response = login(client, email, password)
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# ------------------------------------------------------------------- acceso


def test_protected_endpoints_require_a_session(anon_client: TestClient) -> None:
    response = anon_client.get("/users")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_health_is_public(anon_client: TestClient) -> None:
    assert anon_client.get("/health").status_code == 200


def test_login_returns_a_working_token(anon_client: TestClient, storage: BaseStorage) -> None:
    create_admin(storage)

    response = login(anon_client, "Jefa@Example.com")  # El correo no distingue mayúsculas.

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0
    headers = bearer(body["access_token"])
    assert anon_client.get("/users", headers=headers).status_code == 200
    assert anon_client.get("/auth/me", headers=headers).json()["email"] == "jefa@example.com"


def test_invalid_token_is_rejected(anon_client: TestClient) -> None:
    response = anon_client.get("/users", headers=bearer("token-falso"))
    assert response.status_code == 401


# --------------------------------------------------------------------- login


def test_wrong_credentials_get_the_same_message(
    anon_client: TestClient, storage: BaseStorage
) -> None:
    create_admin(storage)

    wrong_password = login(anon_client, "jefa@example.com", "no-es-la-contraseña")
    unknown_email = login(anon_client, "nadie@example.com")

    for response in (wrong_password, unknown_email):
        assert response.status_code == 401
        assert response.json()["detail"] == INVALID_CREDENTIALS


def test_subscribers_cannot_log_in(anon_client: TestClient, storage: BaseStorage) -> None:
    users(storage).create_user(
        UserCreate(
            name="Lector",
            email="lector@example.com",
            role=UserRole.SUBSCRIBER,
            subscription=Subscription(
                keywords=["fútbol"], threshold=70, mode=SubscriptionMode.SEMANTIC
            ),
        )
    )

    response = login(anon_client, "lector@example.com")

    assert response.status_code == 401
    assert response.json()["detail"] == INVALID_CREDENTIALS


def test_email_is_locked_after_five_failures(anon_client: TestClient, storage: BaseStorage) -> None:
    create_admin(storage)
    for _ in range(5):
        assert login(anon_client, "jefa@example.com", "incorrecta-123").status_code == 401

    response = login(anon_client, "jefa@example.com")  # Ni la contraseña correcta entra.

    assert response.status_code == 429
    assert int(response.headers["retry-after"]) > 0


# ---------------------------------------------------------------- revocación


def test_disabling_an_admin_revokes_the_token(
    anon_client: TestClient, storage: BaseStorage
) -> None:
    create_admin(storage)
    other = create_admin(storage, "soporte@example.com")
    token = token_for(anon_client, "soporte@example.com")

    users(storage).set_enabled(other.id, enabled=False)

    assert anon_client.get("/users", headers=bearer(token)).status_code == 401


def test_password_change_revokes_old_tokens(anon_client: TestClient, storage: BaseStorage) -> None:
    admin = create_admin(storage)
    old_token = token_for(anon_client, "jefa@example.com")

    users(storage).change_password(admin.id, PasswordChange(password=NEW_PASSWORD))

    assert anon_client.get("/users", headers=bearer(old_token)).status_code == 401
    assert login(anon_client, "jefa@example.com", NEW_PASSWORD).status_code == 200


def test_logout_closes_the_sessions(anon_client: TestClient, storage: BaseStorage) -> None:
    create_admin(storage)
    token = token_for(anon_client, "jefa@example.com")

    assert anon_client.post("/auth/logout", headers=bearer(token)).status_code == 204
    assert anon_client.get("/users", headers=bearer(token)).status_code == 401


# --------------------------------------------------------- contraseña propia


def test_change_own_password_returns_a_new_token(
    anon_client: TestClient, storage: BaseStorage
) -> None:
    create_admin(storage)
    old_token = token_for(anon_client, "jefa@example.com")

    response = anon_client.post(
        "/auth/me/password",
        headers=bearer(old_token),
        json={"current_password": PASSWORD, "new_password": NEW_PASSWORD},
    )

    assert response.status_code == 200
    new_token = response.json()["access_token"]
    assert anon_client.get("/users", headers=bearer(old_token)).status_code == 401
    assert anon_client.get("/users", headers=bearer(new_token)).status_code == 200
    assert login(anon_client, "jefa@example.com", NEW_PASSWORD).status_code == 200


def test_change_own_password_requires_the_current_one(
    anon_client: TestClient, storage: BaseStorage
) -> None:
    create_admin(storage)
    token = token_for(anon_client, "jefa@example.com")

    response = anon_client.post(
        "/auth/me/password",
        headers=bearer(token),
        json={"current_password": "no-es-esta", "new_password": NEW_PASSWORD},
    )

    assert response.status_code == 422
