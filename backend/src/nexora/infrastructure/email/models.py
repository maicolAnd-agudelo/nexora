"""Mensajes de correo salientes y sus errores."""

from dataclasses import dataclass


class EmailSendError(Exception):
    """El correo no se pudo enviar (configuración, autenticación o conexión)."""


@dataclass(frozen=True, slots=True)
class OutgoingEmail:
    to_address: str
    to_name: str
    subject: str
    text: str
    html: str
