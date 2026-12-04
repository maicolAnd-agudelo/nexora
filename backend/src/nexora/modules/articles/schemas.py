"""Esquemas de la API de artículos."""

from nexora.modules.articles.models import Article


class ArticleResponse(Article):
    """Representación pública de un titular."""
