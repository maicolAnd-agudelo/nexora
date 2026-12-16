"""Endpoints de contenidos: prueba de extracción del texto de una noticia."""

from fastapi import APIRouter

from nexora.modules.contents.dependencies import ContentServiceDep
from nexora.modules.contents.schemas import ArticlePreview, ArticlePreviewRequest
from nexora.modules.contents.service import SAVED_SELECTOR

router = APIRouter(tags=["contents"])


@router.post(
    "/sources/{source_id}/article-preview",
    response_model=ArticlePreview,
    summary="Probar la extracción de una noticia",
)
async def article_preview(
    source_id: str, data: ArticlePreviewRequest, service: ContentServiceDep
) -> ArticlePreview:
    """Descarga la URL y extrae el texto, sin guardar nada.

    Por defecto usa el article_selector guardado del medio. Con `selector` se prueba otro
    sin cambiar el medio (útil para ajustarlo antes de guardarlo), y con `selector: null`
    se prueba sin selector: JSON-LD y trafilatura.
    """
    selector = data.selector if data.selector_given else SAVED_SELECTOR
    return await service.preview(source_id, str(data.url), selector)
