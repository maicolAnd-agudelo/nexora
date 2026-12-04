"""Endpoints de fuentes y sus feeds."""

from fastapi import APIRouter, status

from nexora.modules.sources.dependencies import SourceServiceDep
from nexora.modules.sources.models import Source
from nexora.modules.sources.schemas import (
    FeedCreate,
    FeedUpdate,
    SourceCreate,
    SourceResponse,
    SourceUpdate,
)

router = APIRouter(prefix="/sources", tags=["sources"])


# ----------------------------------------------------------------------- fuentes


@router.get("", response_model=list[SourceResponse], summary="Listar fuentes")
def list_sources(service: SourceServiceDep) -> list[Source]:
    return service.list_sources()


@router.get("/{source_id}", response_model=SourceResponse, summary="Obtener una fuente")
def get_source(source_id: str, service: SourceServiceDep) -> Source:
    return service.get_source(source_id)


@router.post(
    "",
    response_model=SourceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear una fuente",
)
def create_source(data: SourceCreate, service: SourceServiceDep) -> Source:
    return service.create_source(data)


@router.patch("/{source_id}", response_model=SourceResponse, summary="Editar una fuente")
def update_source(source_id: str, data: SourceUpdate, service: SourceServiceDep) -> Source:
    return service.update_source(source_id, data)


@router.delete(
    "/{source_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Eliminar una fuente"
)
def delete_source(source_id: str, service: SourceServiceDep) -> None:
    service.delete_source(source_id)


@router.post("/{source_id}/enable", response_model=SourceResponse, summary="Activar una fuente")
def enable_source(source_id: str, service: SourceServiceDep) -> Source:
    return service.set_source_enabled(source_id, enabled=True)


@router.post("/{source_id}/disable", response_model=SourceResponse, summary="Pausar una fuente")
def disable_source(source_id: str, service: SourceServiceDep) -> Source:
    return service.set_source_enabled(source_id, enabled=False)


# ------------------------------------------------------------------------- feeds


@router.post(
    "/{source_id}/feeds",
    response_model=SourceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Agregar un feed",
)
def add_feed(source_id: str, data: FeedCreate, service: SourceServiceDep) -> Source:
    return service.add_feed(source_id, data)


@router.patch(
    "/{source_id}/feeds/{feed_id}", response_model=SourceResponse, summary="Editar un feed"
)
def update_feed(
    source_id: str, feed_id: str, data: FeedUpdate, service: SourceServiceDep
) -> Source:
    return service.update_feed(source_id, feed_id, data)


@router.delete(
    "/{source_id}/feeds/{feed_id}", response_model=SourceResponse, summary="Eliminar un feed"
)
def delete_feed(source_id: str, feed_id: str, service: SourceServiceDep) -> Source:
    return service.delete_feed(source_id, feed_id)


@router.post(
    "/{source_id}/feeds/{feed_id}/enable",
    response_model=SourceResponse,
    summary="Activar un feed",
)
def enable_feed(source_id: str, feed_id: str, service: SourceServiceDep) -> Source:
    return service.set_feed_enabled(source_id, feed_id, enabled=True)


@router.post(
    "/{source_id}/feeds/{feed_id}/disable",
    response_model=SourceResponse,
    summary="Pausar un feed",
)
def disable_feed(source_id: str, feed_id: str, service: SourceServiceDep) -> Source:
    return service.set_feed_enabled(source_id, feed_id, enabled=False)
