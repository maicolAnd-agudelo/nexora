"""Tareas del worker. Cada una arma sus servicios, hace su trabajo y libera recursos.

Nunca lanzan excepciones: registran el resultado y devuelven True si todo salió bien,
para que el programador siga funcionando y el CLI pueda devolver un código de salida.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable

from nexora.core.config import get_settings
from nexora.core.exceptions import ConflictError
from nexora.infrastructure.feeds import RssReader
from nexora.infrastructure.http_client import create_http_client
from nexora.infrastructure.persistence import get_storage
from nexora.modules.processing.factory import build_processing_service
from nexora.modules.processing.models import ProcessingStatus, ProcessingTrigger
from nexora.modules.processing.service import ProcessingService

log = logging.getLogger("nexora.worker")

type Action = Callable[[ProcessingService], Awaitable[bool]]


async def _with_service(action: Action) -> bool:
    settings = get_settings()
    # El mismo cliente lee los feeds y descarga las noticias completas del modo IA.
    async with create_http_client(settings) as client:
        service = build_processing_service(get_storage(), settings, RssReader(client), client)
        return await action(service)


def _execute(name: str, action: Action) -> bool:
    try:
        return asyncio.run(_with_service(action))
    except ConflictError as exc:
        log.warning("%s omitida: %s", name, exc)
    except Exception:
        log.exception("%s falló.", name)
    return False


def collect() -> bool:
    async def action(service: ProcessingService) -> bool:
        run = await service.collect_current()
        new = sum(feed.new for feed in run.feeds)
        log.info(
            "Recolección de la edición %s: %s, %d titulares nuevos.", run.edition, run.status, new
        )
        return True

    return _execute("Recolección", action)


def process(trigger: ProcessingTrigger = ProcessingTrigger.SCHEDULED) -> bool:
    async def action(service: ProcessingService) -> bool:
        run = await service.process_closed_edition(trigger)
        if run is None:
            log.info("La edición %s ya estaba procesada.", service.closed_edition())
            return True
        return run.status != ProcessingStatus.FAILED

    return _execute("Procesamiento", action)


def retry() -> bool:
    async def action(service: ProcessingService) -> bool:
        runs = await service.retry_pending()
        return all(run.status != ProcessingStatus.FAILED for run in runs)

    return _execute("Reintento de correos", action)
