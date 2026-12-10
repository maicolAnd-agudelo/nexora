"""Pruebas de la configuración SMTP."""

from typing import Any

import pytest
from pydantic import ValidationError

from nexora.core.config import Settings


def make_settings(**values: Any) -> Settings:
    # _env_file=None: las pruebas no leen tu .env real.
    return Settings(_env_file=None, **values)


def test_email_is_not_configured_by_default() -> None:
    assert make_settings().smtp_configured is False


def test_configured_with_host_and_sender() -> None:
    settings = make_settings(smtp_host="smtp.gmail.com", email_from_address="nexora@gmail.com")
    assert settings.smtp_configured is True


def test_empty_values_mean_not_configured() -> None:
    settings = make_settings(
        smtp_host="", smtp_username="", smtp_password="", email_from_address=""
    )

    assert settings.smtp_host is None
    assert settings.smtp_username is None
    assert settings.smtp_password is None
    assert settings.smtp_configured is False


def test_app_password_spaces_are_removed() -> None:
    settings = make_settings(smtp_username="nexora@gmail.com", smtp_password="abcd efgh ijkl mnop")

    assert settings.smtp_password is not None
    assert settings.smtp_password.get_secret_value() == "abcdefghijklmnop"


def test_username_requires_password() -> None:
    with pytest.raises(ValidationError):
        make_settings(smtp_username="nexora@gmail.com")
