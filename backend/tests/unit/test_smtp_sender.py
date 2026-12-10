"""Pruebas del remitente SMTP con un servidor falso: no se conecta a la red."""

import smtplib
from email.message import EmailMessage
from typing import Any, Self

import pytest

from nexora.core.config import Settings
from nexora.infrastructure.email import (
    EmailSendError,
    OutgoingEmail,
    SmtpEmailSender,
    build_message,
)

WRONG_PASSWORD = "incorrecta"

EMAIL = OutgoingEmail(
    to_address="lector@example.com",
    to_name="Lector Ñandú",
    subject="Tus noticias",
    text="Hola",
    html="<p>Hola</p>",
)


class FakeSMTP:
    def __init__(self, host: str, port: int, timeout: float | None = None, context: Any = None):
        self.host = host
        self.port = port
        self.calls: list[str] = []
        self.credentials: tuple[str, str] | None = None
        self.sent: list[EmailMessage] = []

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.calls.append("quit")

    def starttls(self, context: Any = None) -> None:
        self.calls.append("starttls")

    def login(self, user: str, password: str) -> None:
        if password == WRONG_PASSWORD:
            raise smtplib.SMTPAuthenticationError(535, b"Bad credentials")
        self.calls.append("login")
        self.credentials = (user, password)

    def send_message(self, message: EmailMessage) -> None:
        self.calls.append("send")
        self.sent.append(message)

    def close(self) -> None:
        self.calls.append("close")


@pytest.fixture
def servers(monkeypatch: pytest.MonkeyPatch) -> list[FakeSMTP]:
    created: list[FakeSMTP] = []

    def factory(*args: Any, **kwargs: Any) -> FakeSMTP:
        server = FakeSMTP(*args, **kwargs)
        created.append(server)
        return server

    monkeypatch.setattr(smtplib, "SMTP", factory)
    monkeypatch.setattr(smtplib, "SMTP_SSL", factory)
    return created


def make_settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "smtp_host": "smtp.example.com",
        "smtp_port": 587,
        "smtp_security": "starttls",
        "smtp_username": "nexora@example.com",
        "smtp_password": "abcd efgh ijkl mnop",
        "email_from_address": "nexora@example.com",
        **overrides,
    }
    return Settings(_env_file=None, **values)


def test_message_has_text_and_html() -> None:
    message = build_message(EMAIL, "nexora@example.com", "Nexora")

    assert message["Subject"] == "Tus noticias"
    assert message["To"].addresses[0].addr_spec == "lector@example.com"
    assert message["From"].addresses[0].display_name == "Nexora"
    assert message["Message-ID"]
    assert [part.get_content_type() for part in message.iter_parts()] == [
        "text/plain",
        "text/html",
    ]


def test_starttls_logs_in_and_sends(servers: list[FakeSMTP]) -> None:
    SmtpEmailSender(make_settings()).send(EMAIL)

    [server] = servers
    assert (server.host, server.port) == ("smtp.example.com", 587)
    assert server.calls == ["starttls", "login", "send", "quit"]
    assert server.credentials == ("nexora@example.com", "abcdefghijklmnop")


def test_without_security_or_credentials(servers: list[FakeSMTP]) -> None:
    settings = make_settings(smtp_security="none", smtp_username=None, smtp_password=None)

    SmtpEmailSender(settings).send(EMAIL)

    [server] = servers
    assert server.calls == ["send", "quit"]


def test_wrong_password_raises_clear_error(servers: list[FakeSMTP]) -> None:
    sender = SmtpEmailSender(make_settings(smtp_password=WRONG_PASSWORD))

    with pytest.raises(EmailSendError, match="usuario o la contraseña"):
        sender.send(EMAIL)


def test_not_configured_does_not_connect(servers: list[FakeSMTP]) -> None:
    sender = SmtpEmailSender(make_settings(smtp_host=None))

    with pytest.raises(EmailSendError, match="no está configurado"):
        sender.send(EMAIL)
    assert servers == []


def test_connection_error_is_translated(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*args: Any, **kwargs: Any) -> None:
        raise ConnectionRefusedError("conexión rechazada")

    monkeypatch.setattr(smtplib, "SMTP", refuse)

    with pytest.raises(EmailSendError, match="No se pudo enviar"):
        SmtpEmailSender(make_settings()).send(EMAIL)
