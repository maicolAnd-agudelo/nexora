"""Dependencias de FastAPI del módulo de contenidos."""

from collections.abc import AsyncIterator
from typing import Annotated

import httpx2
from fastapi import Depends

from nexora.core.config import Settings, get_settings
from nexora.infrastructure.http_client import create_http_client
from nexora.infrastructure.persistence import BaseStorage, get_storage
from nexora.modules.contents.repository import ArticleContentRepository
from nexora.modules.contents.service import ContentService
from nexora.modules.sources.repository import SourceRepository


async def get_http_client(
    settings: Annotated[Settings, Depends(get_settings)],
) -> AsyncIterator[httpx2.AsyncClient]:
    # El cliente se abre por petición y se cierra al terminar la respuesta.
    async with create_http_client(settings) as client:
        yield client


def get_content_service(
    storage: Annotated[BaseStorage, Depends(get_storage)],
    settings: Annotated[Settings, Depends(get_settings)],
    client: Annotated[httpx2.AsyncClient, Depends(get_http_client)],
) -> ContentService:
    return ContentService(
        sources=SourceRepository(storage),
        contents=ArticleContentRepository(storage),
        client=client,
        settings=settings,
    )


ContentServiceDep = Annotated[ContentService, Depends(get_content_service)]
