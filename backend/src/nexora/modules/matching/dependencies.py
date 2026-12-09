"""Dependencias de FastAPI del módulo de coincidencias."""

from typing import Annotated

from fastapi import Depends

from nexora.core.config import Settings, get_settings
from nexora.infrastructure.embeddings import EmbedderProvider, load_embedder
from nexora.infrastructure.persistence import BaseStorage, get_storage
from nexora.modules.articles.repository import ArticleRepository
from nexora.modules.matching.repository import MatchingRepository
from nexora.modules.matching.service import MatchingService
from nexora.modules.users.repository import UserRepository


def get_embedder_provider() -> EmbedderProvider:
    return load_embedder


def get_matching_service(
    storage: Annotated[BaseStorage, Depends(get_storage)],
    settings: Annotated[Settings, Depends(get_settings)],
    embedder_provider: Annotated[EmbedderProvider, Depends(get_embedder_provider)],
) -> MatchingService:
    return MatchingService(
        articles=ArticleRepository(storage),
        users=UserRepository(storage),
        matching=MatchingRepository(storage),
        settings=settings,
        embedder_provider=embedder_provider,
    )


MatchingServiceDep = Annotated[MatchingService, Depends(get_matching_service)]
