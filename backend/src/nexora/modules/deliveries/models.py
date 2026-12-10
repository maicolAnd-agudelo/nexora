"""Registro de envíos del correo diario."""

from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, Field

from nexora.core.ids import new_id


class DeliveryStatus(StrEnum):
    SENT = "sent"
    FAILED = "failed"
    SKIPPED = "skipped"


class Delivery(BaseModel):
    """Un registro por usuario y edición; se reemplaza si se vuelve a enviar."""

    id: str = Field(default_factory=new_id)
    edition: date
    user_id: str
    email: str
    status: DeliveryStatus
    articles: int = 0
    keywords_without_news: list[str] = Field(default_factory=list)
    detail: str | None = None  # Error del envío o motivo de la omisión.
    created_at: datetime
    sent_at: datetime | None = None
