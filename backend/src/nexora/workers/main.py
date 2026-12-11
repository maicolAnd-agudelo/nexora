"""Punto de entrada del worker: `nexora-worker <comando>`."""

import argparse
import logging
import signal
import sys
from datetime import datetime
from types import FrameType

from nexora.core.config import get_settings
from nexora.infrastructure.persistence import get_storage
from nexora.modules.processing.models import ProcessingTrigger
from nexora.modules.processing.schedule import (
    collection_trigger,
    next_fire_times,
    processing_trigger,
)
from nexora.workers import jobs
from nexora.workers.scheduler import build_scheduler

log = logging.getLogger("nexora.worker")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nexora-worker", description="Tareas programadas de Nexora."
    )
    commands = parser.add_subparsers(dest="command", required=True, metavar="comando")
    commands.add_parser(
        "run", help="Programador permanente: recolecta, procesa y reintenta según el horario."
    )
    commands.add_parser("collect", help="Recolecta la edición en curso y termina.")
    commands.add_parser("process", help="Procesa la edición que cerró (o la recupera) y termina.")
    commands.add_parser("retry", help="Reintenta los correos fallidos pendientes y termina.")
    return parser


def _stop(signum: int, frame: FrameType | None) -> None:
    # Docker detiene los contenedores con SIGTERM: se convierte en una salida ordenada.
    raise SystemExit(0)


def _log_upcoming() -> None:
    settings = get_settings()
    now = datetime.now(settings.timezone)
    for name, trigger in (
        ("Recolección", collection_trigger(settings)),
        ("Procesamiento", processing_trigger(settings)),
    ):
        upcoming = next_fire_times(trigger, now, 1)
        if upcoming:
            log.info("%s: próxima a las %s.", name, upcoming[0].strftime("%Y-%m-%d %H:%M"))


def start_scheduler() -> None:
    settings = get_settings()
    log.info("Worker iniciado. Zona horaria: %s.", settings.app_timezone)

    # Recuperación: la edición anterior si quedó pendiente, y los reintentos vencidos.
    jobs.process(ProcessingTrigger.RECOVERY)
    jobs.retry()

    scheduler = build_scheduler(settings)
    _log_upcoming()
    signal.signal(signal.SIGTERM, _stop)
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        log.info("Worker detenido.")
    finally:
        if scheduler.running:
            scheduler.shutdown(wait=False)


def run() -> None:
    args = _parser().parse_args()
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    get_storage().initialize()

    if args.command == "run":
        start_scheduler()
        return

    commands = {"collect": jobs.collect, "process": jobs.process, "retry": jobs.retry}
    sys.exit(0 if commands[args.command]() else 1)
