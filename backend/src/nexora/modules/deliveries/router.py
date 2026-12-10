"""Endpoints del correo diario."""

import asyncio
from datetime import date

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import HTMLResponse, PlainTextResponse, Response

from nexora.infrastructure.email import EmailSendError
from nexora.modules.deliveries.dependencies import DeliveryServiceDep
from nexora.modules.deliveries.models import Delivery
from nexora.modules.deliveries.schemas import (
    DeliveryRunResult,
    EmailTestRequest,
    EmailTestResult,
)

router = APIRouter(prefix="/deliveries", tags=["deliveries"])


@router.get("", response_model=list[Delivery])
def list_deliveries(service: DeliveryServiceDep, edition: date | None = None) -> list[Delivery]:
    return service.list_deliveries(edition)


@router.get("/preview", response_class=HTMLResponse)
def preview(
    service: DeliveryServiceDep,
    user_id: str,
    edition: date | None = None,
    text: bool = False,
) -> Response:
    """El correo de un usuario tal como se enviaría. Ábrelo en el navegador."""
    rendered = service.preview(user_id, edition)
    if text:
        return PlainTextResponse(rendered.text)
    return HTMLResponse(rendered.html)


@router.post("/test", response_model=EmailTestResult)
async def send_test(request: EmailTestRequest, service: DeliveryServiceDep) -> EmailTestResult:
    """Correo de prueba. Con user_id envía el correo real de ese usuario a la dirección dada."""
    try:
        return await asyncio.to_thread(service.send_test, request)
    except EmailSendError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.post("/send", response_model=DeliveryRunResult)
async def send_edition(
    service: DeliveryServiceDep, edition: date | None = None, force: bool = False
) -> DeliveryRunResult:
    """Envía el correo de la edición. Usa las coincidencias calculadas por /matching/run."""
    return await asyncio.to_thread(service.send_edition, edition, force)
