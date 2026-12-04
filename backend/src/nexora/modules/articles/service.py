"""Consulta de titulares."""

from datetime import date

from nexora.core.config import Settings
from nexora.core.editions import current_edition
from nexora.modules.articles.models import Article
from nexora.modules.articles.repository import ArticleRepository


class ArticleService:
    def __init__(self, repository: ArticleRepository, settings: Settings) -> None:
        self._repository = repository
        self._settings = settings

    def list_articles(self, edition: date | None = None) -> list[Article]:
        """Titulares de la edición indicada (por defecto, la edición en curso), más recientes primero."""
        target = edition or current_edition(self._settings)
        articles = self._repository.list_by_edition(target)
        return sorted(articles, key=lambda article: article.published_at, reverse=True)