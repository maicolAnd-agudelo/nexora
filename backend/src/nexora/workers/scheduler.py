"""Programador del worker con APScheduler."""

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger

from nexora.core.config import Settings
from nexora.modules.processing.schedule import collection_trigger, processing_trigger
from nexora.workers import jobs

# Cada cuánto se revisa si hay un reintento vencido. El intervalo real entre reintentos
# lo define DELIVERY_RETRY_INTERVAL_MINUTES.
RETRY_CHECK_MINUTES = 5

# Si el worker se retrasa (por ejemplo, el equipo se suspendió), la tarea aún se ejecuta
# dentro de esta ventana. Para las 19:00, la recuperación al arrancar cubre el resto.
MISFIRE_GRACE_SECONDS = 3600


def build_scheduler(settings: Settings) -> BlockingScheduler:
    scheduler = BlockingScheduler(
        timezone=settings.timezone,
        job_defaults={
            "coalesce": True,  # Si se acumularon ejecuciones, se hace solo una.
            "max_instances": 1,
            "misfire_grace_time": MISFIRE_GRACE_SECONDS,
        },
    )
    scheduler.add_job(jobs.collect, collection_trigger(settings), id="collect", name="Recolección")
    scheduler.add_job(
        jobs.process, processing_trigger(settings), id="process", name="Procesamiento"
    )
    scheduler.add_job(
        jobs.retry,
        IntervalTrigger(minutes=RETRY_CHECK_MINUTES, timezone=settings.timezone),
        id="retry",
        name="Reintento de correos",
    )
    return scheduler
