"""Esquemas de la API de contenidos."""

from cssselect import SelectorError, parse
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

from nexora.infrastructure.extraction import ExtractionMethod


class ArticlePreviewRequest(BaseModel):
    """URL de la noticia y, opcionalmente, un selector para probar sin guardarlo.

    - Sin el campo ``selector``: se usa el article_selector guardado del medio.
    - ``"selector": ".nota p"``: se prueba ese selector; el medio no cambia.
    - ``"selector": null``: se prueba sin selector (JSON-LD y trafilatura).
    """

    model_config = ConfigDict(extra="forbid")

    url: HttpUrl
    selector: str | None = Field(default=None, min_length=1, max_length=500)

    @field_validator("selector", mode="before")
    @classmethod
    def _strip(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("selector")
    @classmethod
    def _valid_css(cls, value: str | None) -> str | None:
        if value is None:
            return value
        try:
            parse(value)
        except SelectorError as exc:
            raise ValueError(f"El selector CSS no es válido: {exc}") from exc
        return value

    @property
    def selector_given(self) -> bool:
        """True si la petición trae el campo selector, aunque sea null."""
        return "selector" in self.model_fields_set


class ArticlePreview(BaseModel):
    """Qué texto sacaría Nexora de una noticia, sin guardar nada."""

    source_id: str
    url: str
    selector: str | None  # El selector con el que se probó.
    saved_selector: str | None  # El article_selector guardado del medio.
    status_code: int | None
    method: ExtractionMethod | None  # None: no se encontró el texto.
    partial: bool  # True si el medio indica que es solo una parte de la noticia.
    chars: int
    text: str
    error: str | None
