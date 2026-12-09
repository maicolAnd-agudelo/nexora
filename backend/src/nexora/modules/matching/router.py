"""Endpoints de coincidencias entre palabras clave y titulares."""

import asyncio
from datetime import date

from fastapi import APIRouter

from nexora.modules.matching.dependencies import MatchingServiceDep
from nexora.modules.matching.schemas import (
    KeywordTestRequest,
    KeywordTestResponse,
    MatchDetail,
    MatchingRunResult,
)

router = APIRouter(prefix="/matching", tags=["matching"])

# El cálculo de embeddings usa CPU: se ejecuta en un hilo para no bloquear la API.


@router.post(
    "/test",
    response_model=KeywordTestResponse,
    summary="Probar una palabra clave contra los titulares de una edición (no guarda nada)",
)
async def test_keyword(
    data: KeywordTestRequest, service: MatchingServiceDep
) -> KeywordTestResponse:
    return await asyncio.to_thread(service.test_keyword, data)


@router.post(
    "/run",
    response_model=MatchingRunResult,
    summary="Calcular las coincidencias semánticas de una edición (por defecto, la actual)",
)
async def run_matching(
    service: MatchingServiceDep, edition: date | None = None
) -> MatchingRunResult:
    return await asyncio.to_thread(service.run_semantic, edition)


@router.get(
    "/matches",
    response_model=list[MatchDetail],
    summary="Coincidencias de una edición, con los datos de cada titular",
)
def list_matches(
    service: MatchingServiceDep,
    edition: date | None = None,
    user_id: str | None = None,
) -> list[MatchDetail]:
    return service.list_matches(edition, user_id)
