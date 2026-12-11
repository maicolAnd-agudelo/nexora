"""Horarios del procesamiento automático. Los usan el worker y la API."""

from datetime import datetime, timedelta

from apscheduler.triggers.cron import CronTrigger

from nexora.core.config import Settings


def collection_trigger(settings: Settings) -> CronTrigger:
    return CronTrigger.from_crontab(settings.collection_cron, timezone=settings.timezone)


def processing_trigger(settings: Settings) -> CronTrigger:
    # El procesamiento va siempre a la hora de cierre de la edición.
    return CronTrigger(hour=settings.processing_hour, minute=0, timezone=settings.timezone)


def next_fire_times(trigger: CronTrigger, now: datetime, count: int) -> list[datetime]:
    """Las próximas `count` ejecuciones de un horario a partir de `now`."""
    times: list[datetime] = []
    current = now
    for _ in range(count):
        fire_time = trigger.get_next_fire_time(None, current)
        if fire_time is None:
            break
        times.append(fire_time)
        current = fire_time + timedelta(seconds=1)
    return times
