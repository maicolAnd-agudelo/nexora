"""Esquemas de la API de contenidos."""

from pydantic import BaseModel, ConfigDict, HttpUrl

from nexora.infrastructure.extraction import ExtractionMethod


class ArticlePreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: HttpUrl


class ArticlePreview(BaseModel):
    """Qué texto sacaría Nexora de una noticia, sin guardar nada."""

    source_id: str
    url: str
    selector: str | None
    status_code: int | None
    method: ExtractionMethod | None  # None: no se encontró el texto.
    partial: bool  # True si el medio indica que es solo una parte de la noticia.
    chars: int
    text: str
    error: str | None
