"""Dependencias de FastAPI del módulo de IA."""

from typing import Annotated

from fastapi import Depends

from nexora.core.config import Settings, get_settings
from nexora.infrastructure.embeddings import EmbedderProvider
from nexora.infrastructure.persistence import BaseStorage, get_storage
from nexora.modules.ai.matching import AIMatchingService
from nexora.modules.ai.provider import ProviderFactory, build_provider
from nexora.modules.ai.repository import AIConfigRepository, SummaryRepository
from nexora.modules.ai.service import AIService
from nexora.modules.articles.repository import ArticleRepository
from nexora.modules.contents.dependencies import ContentServiceDep
from nexora.modules.contents.service import ContentService
from nexora.modules.matching.dependencies import get_embedder_provider
from nexora.modules.matching.repository import MatchingRepository
from nexora.modules.users.repository import UserRepository


def get_provider_factory() -> ProviderFactory:
    return build_provider


def get_ai_service(
    storage: Annotated[BaseStorage, Depends(get_storage)],
    settings: Annotated[Settings, Depends(get_settings)],
    contents: ContentServiceDep,
    embedder_provider: Annotated[EmbedderProvider, Depends(get_embedder_provider)],
    provider_factory: Annotated[ProviderFactory, Depends(get_provider_factory)],
) -> AIService:
    return AIService(
        configs=AIConfigRepository(storage),
        articles=ArticleRepository(storage),
        contents=contents,
        settings=settings,
        embedder_provider=embedder_provider,
        provider_factory=provider_factory,
    )


def get_ai_matching_service(
    storage: Annotated[BaseStorage, Depends(get_storage)],
    settings: Annotated[Settings, Depends(get_settings)],
    contents: ContentServiceDep,
    embedder_provider: Annotated[EmbedderProvider, Depends(get_embedder_provider)],
    provider_factory: Annotated[ProviderFactory, Depends(get_provider_factory)],
) -> AIMatchingService:
    return create_ai_matching_service(
        storage, settings, contents, embedder_provider, provider_factory
    )


def create_ai_matching_service(
    storage: BaseStorage,
    settings: Settings,
    contents: ContentService,
    embedder_provider: EmbedderProvider,
    provider_factory: ProviderFactory = build_provider,
) -> AIMatchingService:
    """Sin FastAPI: lo usan la dependencia de arriba y el worker."""
    return AIMatchingService(
        configs=AIConfigRepository(storage),
        articles=ArticleRepository(storage),
        users=UserRepository(storage),
        matching=MatchingRepository(storage),
        summaries=SummaryRepository(storage),
        contents=contents,
        settings=settings,
        embedder_provider=embedder_provider,
        provider_factory=provider_factory,
    )


AIServiceDep = Annotated[AIService, Depends(get_ai_service)]
AIMatchingServiceDep = Annotated[AIMatchingService, Depends(get_ai_matching_service)]
