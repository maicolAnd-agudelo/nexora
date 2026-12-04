"""Dependencias de FastAPI del módulo de recolección."""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends

from nexora.core.config import Settings, get_settings
from nexora.infrastructure.feeds import FeedReader, RssReader
from nexora.infrastructure.http_client import create_http_client
from nexora.infrastructure.persistence import BaseStorage, get_storage
from nexora.modules.articles.repository import ArticleRepository
from nexora.modules.scraping.repository import ScrapingRunRepository
from nexora.modules.scraping.service import CollectionService
from nexora.modules.sources.repository import SourceRepository


async def get_feed_reader(
    settings: Annotated[Settings, Depends(get_settings)],
) -> AsyncIterator[FeedReader]:
    # El cliente HTTP se abre por petición y se cierra al terminar la respuesta.
    async with create_http_client(settings) as client:
        yield RssReader(client)


def get_collection_service(
    storage: Annotated[BaseStorage, Depends(get_storage)],
    reader: Annotated[FeedReader, Depends(get_feed_reader)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CollectionService:
    return CollectionService(
        sources=SourceRepository(storage),
        articles=ArticleRepository(storage),
        runs=ScrapingRunRepository(storage),
        reader=reader,
        settings=settings,
    )


def get_run_repository(
    storage: Annotated[BaseStorage, Depends(get_storage)],
) -> ScrapingRunRepository:
    return ScrapingRunRepository(storage)


CollectionServiceDep = Annotated[CollectionService, Depends(get_collection_service)]
ScrapingRunRepositoryDep = Annotated[ScrapingRunRepository, Depends(get_run_repository)]
