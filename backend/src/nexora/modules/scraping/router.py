"""Endpoints de recolección, ejecuciones y vista previa de fuentes."""

from fastapi import APIRouter

from nexora.modules.scraping.dependencies import CollectionServiceDep, ScrapingRunRepositoryDep
from nexora.modules.scraping.models import ScrapingRun
from nexora.modules.scraping.schemas import ScrapingRunResponse, SourcePreview

router = APIRouter(tags=["scraping"])


@router.post(
    "/scraping/collect",
    response_model=ScrapingRunResponse,
    summary="Recolectar titulares de la edición en curso",
)
async def collect(service: CollectionServiceDep) -> ScrapingRun:
    return await service.collect_current_edition()


@router.get(
    "/scraping/runs",
    response_model=list[ScrapingRunResponse],
    summary="Ejecuciones recientes, más nuevas primero",
)
def list_runs(repository: ScrapingRunRepositoryDep) -> list[ScrapingRun]:
    return repository.list_recent()


@router.post(
    "/sources/{source_id}/preview",
    response_model=SourcePreview,
    summary="Probar los feeds de una fuente sin guardar resultados",
)
async def preview_source(source_id: str, service: CollectionServiceDep) -> SourcePreview:
    return await service.preview(source_id)
