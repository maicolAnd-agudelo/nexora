"""Endpoints de IA: configuración, estado, prueba con datos reales y cálculo manual."""

import asyncio
from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from nexora.infrastructure.ai import AIError
from nexora.modules.ai.dependencies import AIMatchingServiceDep, AIServiceDep
from nexora.modules.ai.models import AIConfig
from nexora.modules.ai.schemas import (
    AIConfigUpdate,
    AIRunResponse,
    AIStatus,
    AITestRequest,
    AITestResponse,
)

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/config", response_model=AIConfig, summary="Configuración de la IA")
def get_config(service: AIServiceDep) -> AIConfig:
    return service.get_config()


@router.put("/config", response_model=AIConfig, summary="Guardar la configuración de la IA")
def update_config(data: AIConfigUpdate, service: AIServiceDep) -> AIConfig:
    """Reemplaza la configuración completa. Se guarda en DATA/ai_config.json."""
    return service.update_config(data)


@router.get("/status", response_model=AIStatus, summary="Estado del proveedor de IA")
async def ai_status(service: AIServiceDep) -> AIStatus:
    return await asyncio.to_thread(service.status)


@router.post("/test", response_model=AITestResponse, summary="Probar la IA con una palabra clave")
async def ai_test(request: AITestRequest, service: AIServiceDep) -> AITestResponse:
    """Preselección, score con IA y resumen de una palabra clave sobre una edición.

    Mide el tiempo de cada llamada. Con `model` se prueba otro modelo sin cambiar la
    configuración. No guarda scores ni resúmenes.
    """
    try:
        return await service.test(request)
    except AIError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post("/run", response_model=AIRunResponse, summary="Calcular coincidencias del modo IA")
async def run_ai(
    service: AIMatchingServiceDep,
    edition: Annotated[date | None, Query(description="Por defecto, la edición en curso.")] = None,
) -> AIRunResponse:
    """Score con IA, coincidencias y resúmenes de los usuarios en modo IA, como POST
    /matching/run para el modo semántico. Guarda el resultado; no recolecta, no envía
    correos ni limpia.

    Si la IA falla se usa el respaldo semántico y el motivo queda en `error` (respuesta
    200). Si hay otro cálculo en curso responde 409.
    """
    result = await service.run(edition)
    assert result.edition is not None
    return AIRunResponse(edition=result.edition, error=result.error, **result.summary())
