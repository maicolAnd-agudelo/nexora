"""Aviso por correo a los administradores cuando un procesamiento real termina mal."""

import logging
from dataclasses import dataclass

from nexora.infrastructure.email import EmailSender, OutgoingEmail
from nexora.modules.deliveries.digest import edition_label
from nexora.modules.deliveries.renderer import RenderedEmail, render_templates
from nexora.modules.processing.models import (
    ProcessingRun,
    ProcessingStatus,
    StepName,
    StepStatus,
)
from nexora.modules.users.repository import UserRepository

log = logging.getLogger(__name__)

STEP_LABELS = {
    StepName.COLLECTION: "Recolección",
    StepName.MATCHING: "Coincidencias",
    StepName.AI: "Modo IA",
    StepName.DELIVERY: "Correo",
    StepName.CLEANUP: "Limpieza",
}
STEP_STATUS_LABELS = {
    StepStatus.PENDING: "pendiente",
    StepStatus.RUNNING: "en curso",
    StepStatus.SUCCESS: "correcto",
    StepStatus.PARTIAL: "con errores",
    StepStatus.FAILED: "falló",
    StepStatus.SKIPPED: "omitido",
}
TRIGGER_LABELS = {
    "scheduled": "programado",
    "manual": "manual",
    "recovery": "recuperación al arrancar",
}


@dataclass(frozen=True, slots=True)
class AlertStep:
    label: str
    status: str
    error: str | None


@dataclass(frozen=True, slots=True)
class AlertContent:
    headline: str
    explanation: str
    color: str
    edition_label: str
    error: str | None
    steps: list[AlertStep]
    run_id: str
    trigger: str


def build_alert(run: ProcessingRun) -> AlertContent:
    failed = run.status == ProcessingStatus.FAILED
    return AlertContent(
        headline="El procesamiento falló" if failed else "Procesamiento con errores",
        explanation=(
            "Un paso falló y el procesamiento se detuvo: los datos de la edición se "
            "conservan para volver a procesarla."
            if failed
            else "El procesamiento terminó, pero algunos pasos tuvieron errores. Revisa el "
            "detalle de cada paso."
        ),
        color="#b91c1c" if failed else "#b45309",
        edition_label=edition_label(run.edition),
        error=run.error,
        steps=[
            AlertStep(
                label=STEP_LABELS.get(step.name, step.name),
                status=STEP_STATUS_LABELS.get(step.status, step.status),
                error=step.error,
            )
            for step in run.steps
        ],
        run_id=run.id,
        trigger=TRIGGER_LABELS.get(run.trigger, run.trigger),
    )


def render_alert(run: ProcessingRun) -> RenderedEmail:
    alert = build_alert(run)
    subject = f"Nexora · {alert.headline} ({alert.edition_label})"
    return render_templates("alert", subject, {"alert": alert})


class AdminAlertService:
    """Sus métodos bloquean (SMTP): llamarlos fuera del hilo de eventos."""

    def __init__(self, users: UserRepository, sender: EmailSender) -> None:
        self._users = users
        self._sender = sender

    def notify(self, run: ProcessingRun) -> int:
        """Envía el aviso a todos los administradores activos. Devuelve cuántos se enviaron.

        Nunca lanza excepciones: un aviso que no sale no debe cambiar el procesamiento.
        """
        try:
            admins = [user for user in self._users.list_all() if user.is_active_admin]
            if not admins:
                log.warning(
                    "Edición %s: no hay administradores activos a quién avisar.", run.edition
                )
                return 0
            rendered = render_alert(run)
        except Exception:
            log.exception("No se pudo preparar el aviso de la edición %s.", run.edition)
            return 0

        sent = 0
        for admin in admins:
            try:
                self._sender.send(
                    OutgoingEmail(
                        to_address=admin.email,
                        to_name=admin.name,
                        subject=rendered.subject,
                        text=rendered.text,
                        html=rendered.html,
                    )
                )
                sent += 1
            except Exception as exc:
                log.warning("No se pudo avisar a %s: %s", admin.email, exc)
        log.info("Edición %s: aviso enviado a %d administradores.", run.edition, sent)
        return sent
