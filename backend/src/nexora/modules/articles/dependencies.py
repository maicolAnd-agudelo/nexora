"""Dependencias de FastAPI del módulo de artículos."""

from typing import Annotated

from fastapi import Depends

from nexora.core.config import Settings, get_settings
from nexora.infrastructure.persistence import BaseStorage, get_storage
from nexora.modules.articles.repository import ArticleRepository
from nexora.modules.articles.service import ArticleService


def get_article_service(
    storage: Annotated[BaseStorage, Depends(get_storage)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ArticleService:
    return ArticleService(ArticleRepository(storage), settings)


ArticleServiceDep = Annotated[ArticleService, Depends(get_article_service)]
