"""Endpoints de titulares."""

from datetime import date

from fastapi import APIRouter

from nexora.modules.articles.dependencies import ArticleServiceDep
from nexora.modules.articles.models import Article
from nexora.modules.articles.schemas import ArticleResponse

router = APIRouter(prefix="/articles", tags=["articles"])


@router.get(
    "",
    response_model=list[ArticleResponse],
    summary="Listar titulares de una edición (por defecto, la edición en curso)",
)
def list_articles(service: ArticleServiceDep, edition: date | None = None) -> list[Article]:
    return service.list_articles(edition)
