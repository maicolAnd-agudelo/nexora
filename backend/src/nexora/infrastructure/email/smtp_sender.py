"""Envío de correo por SMTP con la librería estándar."""

import smtplib
import ssl
from email.headerregistry import Address
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

import certifi

from nexora.core.config import Settings
from nexora.infrastructure.email.models import EmailSendError, OutgoingEmail


def build_message(email: OutgoingEmail, from_address: str, from_name: str) -> EmailMessage:
    """Mensaje con versión de texto y HTML; el cliente muestra la que soporte."""
    message = EmailMessage()
    message["Subject"] = email.subject
    message["From"] = Address(display_name=from_name, addr_spec=from_address)
    message["To"] = Address(display_name=email.to_name, addr_spec=email.to_address)
    message["Date"] = formatdate(usegmt=True)
    message["Message-ID"] = make_msgid(domain=from_address.rsplit("@", 1)[1])
    message.set_content(email.text)
    message.add_alternative(email.html, subtype="html")
    return message


def _tls_context() -> ssl.SSLContext:
    # certifi garantiza certificados raíz aunque el Python instalado no use los del sistema.
    return ssl.create_default_context(cafile=certifi.where())


class SmtpEmailSender:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def send(self, email: OutgoingEmail) -> None:
        settings = self._settings
        if not settings.smtp_configured:
            raise EmailSendError(
                "El correo no está configurado: define SMTP_HOST y EMAIL_FROM_ADDRESS en el .env."
            )
        assert settings.email_from_address is not None
        message = build_message(email, settings.email_from_address, settings.email_from_name)

        try:
            with self._connect() as smtp:
                if settings.smtp_username and settings.smtp_password:
                    smtp.login(settings.smtp_username, settings.smtp_password.get_secret_value())
                smtp.send_message(message)
        except smtplib.SMTPAuthenticationError as exc:
            raise EmailSendError(
                "El servidor SMTP rechazó el usuario o la contraseña. "
                "En Gmail usa una contraseña de aplicación."
            ) from exc
        except smtplib.SMTPRecipientsRefused as exc:
            raise EmailSendError(
                f"El servidor rechazó el destinatario {email.to_address}."
            ) from exc
        except (smtplib.SMTPException, OSError) as exc:
            raise EmailSendError(f"No se pudo enviar el correo: {exc}") from exc

    def _connect(self) -> smtplib.SMTP:
        settings = self._settings
        host = settings.smtp_host
        assert host is not None
        timeout = settings.smtp_timeout_seconds

        if settings.smtp_security == "ssl":
            return smtplib.SMTP_SSL(
                host, settings.smtp_port, timeout=timeout, context=_tls_context()
            )

        smtp = smtplib.SMTP(host, settings.smtp_port, timeout=timeout)
        if settings.smtp_security == "starttls":
            try:
                smtp.starttls(context=_tls_context())
            except Exception:
                smtp.close()
                raise
        return smtp
