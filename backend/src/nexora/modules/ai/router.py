"""Endpoints de IA: configuración, estado del proveedor y prueba con datos reales."""

import asyncio

from fastapi import APIRouter, HTTPException, status

from nexora.infrastructure.ai import AIError
from nexora.modules.ai.dependencies import AIServiceDep
from nexora.modules.ai.models import AIConfig
from nexora.modules.ai.schemas import AIConfigUpdate, AIStatus, AITestRequest, AITestResponse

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
