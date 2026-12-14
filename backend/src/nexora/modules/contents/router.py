"""Endpoints de contenidos: prueba de extracción del texto de una noticia."""

from fastapi import APIRouter

from nexora.modules.contents.dependencies import ContentServiceDep
from nexora.modules.contents.schemas import ArticlePreview, ArticlePreviewRequest

router = APIRouter(tags=["contents"])


@router.post(
    "/sources/{source_id}/article-preview",
    response_model=ArticlePreview,
    summary="Probar la extracción de una noticia",
)
async def article_preview(
    source_id: str, data: ArticlePreviewRequest, service: ContentServiceDep
) -> ArticlePreview:
    """Descarga la URL y extrae el texto con el article_selector del medio (o trafilatura).

    No guarda nada: sirve para ajustar el selector antes de usar el modo IA.
    """
    return await service.preview(source_id, str(data.url))
