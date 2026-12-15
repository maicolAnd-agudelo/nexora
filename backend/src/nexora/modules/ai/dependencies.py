"""Dependencias de FastAPI del módulo de IA."""

from typing import Annotated

from fastapi import Depends

from nexora.core.config import Settings, get_settings
from nexora.infrastructure.embeddings import EmbedderProvider
from nexora.infrastructure.persistence import BaseStorage, get_storage
from nexora.modules.ai.provider import ProviderFactory, build_provider
from nexora.modules.ai.repository import AIConfigRepository
from nexora.modules.ai.service import AIService
from nexora.modules.articles.repository import ArticleRepository
from nexora.modules.contents.dependencies import ContentServiceDep
from nexora.modules.matching.dependencies import get_embedder_provider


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


AIServiceDep = Annotated[AIService, Depends(get_ai_service)]
