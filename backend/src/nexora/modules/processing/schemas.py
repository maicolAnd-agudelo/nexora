"""Esquemas de la API de procesamiento."""

from datetime import date, datetime

from pydantic import BaseModel


class ProcessingSchedule(BaseModel):
    """Horario calculado desde la configuración; el worker debe estar corriendo para cumplirlo."""

    timezone: str
    collection_cron: str
    processing_hour: int
    current_edition: date
    closed_edition: date
    next_collections: list[datetime]
    next_processing: datetime
    pending_retries: int
