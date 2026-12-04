"""Dependencias de FastAPI del módulo de fuentes."""

from typing import Annotated

from fastapi import Depends

from nexora.infrastructure.persistence import BaseStorage, get_storage
from nexora.modules.sources.repository import SourceRepository
from nexora.modules.sources.service import SourceService


def get_source_service(
    storage: Annotated[BaseStorage, Depends(get_storage)],
) -> SourceService:
    return SourceService(SourceRepository(storage))


SourceServiceDep = Annotated[SourceService, Depends(get_source_service)]
