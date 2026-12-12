"""Endpoints del procesamiento de ediciones."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query

from nexora.modules.processing.dependencies import ProcessingServiceDep
from nexora.modules.processing.models import ProcessingRun, ProcessingTrigger
from nexora.modules.processing.schemas import ProcessingSchedule

router = APIRouter(prefix="/processing", tags=["processing"])


@router.post("/run", response_model=ProcessingRun)
async def run_processing(
    service: ProcessingServiceDep, edition: date | None = None, dry_run: bool = False
) -> ProcessingRun:
    """Procesa una edición a mano: recolección final, matching, correo y limpieza.

    Por defecto procesa la última edición cerrada. Con dry_run=true es un ensayo:
    recolecta y calcula, arma los correos y cuenta cuántos saldrían, pero no envía
    ni registra nada y conserva los datos. No afecta el procesamiento real de las 19:00.
    """
    target = edition or service.closed_edition()
    return await service.process(target, ProcessingTrigger.MANUAL, dry_run=dry_run)


@router.get("/runs", response_model=list[ProcessingRun])
def list_runs(
    service: ProcessingServiceDep,
    edition: date | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 20,
) -> list[ProcessingRun]:
    return service.list_runs(edition, limit)


@router.get("/schedule", response_model=ProcessingSchedule)
def schedule(service: ProcessingServiceDep) -> ProcessingSchedule:
    """Próximas ejecuciones según la configuración (el worker debe estar corriendo)."""
    return service.schedule()
