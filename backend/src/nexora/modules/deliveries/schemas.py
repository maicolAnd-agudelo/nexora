"""Esquemas de la API de envíos."""

from datetime import date

from pydantic import BaseModel, ConfigDict, EmailStr

from nexora.modules.deliveries.models import Delivery


class EmailTestRequest(BaseModel):
    """Sin user_id: mensaje corto de verificación. Con user_id: el correo real de ese usuario."""

    model_config = ConfigDict(extra="forbid")

    to: EmailStr
    user_id: str | None = None
    edition: date | None = None


class EmailTestResult(BaseModel):
    to: str
    subject: str


class DeliveryRunResult(BaseModel):
    edition: date
    sent: int
    failed: int
    skipped: int
    already_sent: int
    deliveries: list[Delivery]


class DeliveryPlan(BaseModel):
    """Ensayo: lo que se enviaría en una edición, sin enviar ni registrar nada."""

    edition: date
    would_send: int
    skipped: int
    already_sent: int
