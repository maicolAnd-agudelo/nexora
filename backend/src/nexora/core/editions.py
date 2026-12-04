"""Ediciones diarias.

Cada edición se identifica por la fecha en que cierra y cubre la ventana
[día anterior a PROCESSING_HOUR, día a PROCESSING_HOUR) en la zona configurada.
Ejemplo con 19:00: la edición 2026-12-04 va del 3 de diciembre 19:00
al 4 de diciembre 18:59:59.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from nexora.core.clock import utc_now
from nexora.core.config import Settings


@dataclass(frozen=True)
class EditionWindow:
    start: datetime
    end: datetime

    def contains(self, moment: datetime) -> bool:
        """Intervalo semiabierto: incluye el inicio y excluye el final."""
        return self.start <= moment < self.end


def edition_for(moment: datetime, tz: ZoneInfo, processing_hour: int) -> date:
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError("Se requiere una fecha con zona horaria.")

    local = moment.astimezone(tz)
    if local.hour >= processing_hour:
        return local.date() + timedelta(days=1)
    return local.date()


def window_for(edition: date, tz: ZoneInfo, processing_hour: int) -> EditionWindow:
    cutoff = time(hour=processing_hour)
    return EditionWindow(
        start=datetime.combine(edition - timedelta(days=1), cutoff, tzinfo=tz),
        end=datetime.combine(edition, cutoff, tzinfo=tz),
    )


def current_edition(settings: Settings, now: datetime | None = None) -> date:
    return edition_for(now or utc_now(), settings.timezone, settings.processing_hour)


def edition_window(settings: Settings, edition: date) -> EditionWindow:
    return window_for(edition, settings.timezone, settings.processing_hour)
