"""Contrato de los remitentes de correo."""

from typing import Protocol

from nexora.infrastructure.email.models import OutgoingEmail


class EmailSender(Protocol):
    """Envía un correo. Es bloqueante: llamarlo fuera del hilo de eventos."""

    def send(self, email: OutgoingEmail) -> None:
        """Lanza EmailSendError si el envío falla."""
        ...
