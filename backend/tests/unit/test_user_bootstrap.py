"""Pruebas de la creación del administrador inicial."""

import logging

import pytest
from pydantic import ValidationError

from nexora.core.config import Settings
from nexora.core.security import verify_password
from nexora.infrastructure.persistence import Collection, JSONStorage
from nexora.modules.users.bootstrap import bootstrap_initial_admin

PASSWORD = "contraseña-segura-123"


def settings(**values: str) -> Settings:
    # _env_file=None: la prueba no lee el .env local.
    return Settings(_env_file=None, **values)


def test_creates_admin_when_none_exists(storage: JSONStorage) -> None:
    admin = bootstrap_initial_admin(
        storage, settings(initial_admin_email="Admin@Example.com", initial_admin_password=PASSWORD)
    )

    assert admin is not None
    [record] = storage.list_all(Collection.USERS)
    assert record["email"] == "admin@example.com"
    assert record["role"] == "admin"
    assert verify_password(PASSWORD, record["password_hash"])


def test_does_nothing_when_an_admin_exists(storage: JSONStorage) -> None:
    configured = settings(initial_admin_email="admin@example.com", initial_admin_password=PASSWORD)
    bootstrap_initial_admin(storage, configured)

    again = bootstrap_initial_admin(
        storage, settings(initial_admin_email="otro@example.com", initial_admin_password=PASSWORD)
    )

    assert again is None
    assert len(storage.list_all(Collection.USERS)) == 1


def test_warns_when_not_configured(storage: JSONStorage, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        result = bootstrap_initial_admin(storage, settings())

    assert result is None
    assert storage.list_all(Collection.USERS) == []
    assert "No hay administradores" in caplog.text


def test_short_password_prevents_startup(storage: JSONStorage) -> None:
    with pytest.raises(ValidationError):
        bootstrap_initial_admin(
            storage,
            settings(initial_admin_email="admin@example.com", initial_admin_password="corta"),
        )
