"""Esquemas de entrada y salida de la API de fuentes."""

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator

from nexora.core.enums import SourceType
from nexora.modules.sources.models import (
    HtmlSelectors,
    NonEmptyStr,
    Source,
    validate_selectors_for_type,
)


class _InputSchema(BaseModel):
    # Rechaza campos desconocidos: un error de tipeo responde 422 en lugar de ignorarse.
    model_config = ConfigDict(extra="forbid")


# ------------------------------------------------------------------------- feeds


class FeedCreate(_InputSchema):
    url: HttpUrl
    section: NonEmptyStr | None = None
    enabled: bool = True


class FeedUpdate(_InputSchema):
    url: HttpUrl | None = None
    section: NonEmptyStr | None = None

    @field_validator("url")
    @classmethod
    def url_cannot_be_null(cls, value: HttpUrl | None) -> HttpUrl | None:
        if value is None:
            raise ValueError("La url no puede ser null.")
        return value


# ----------------------------------------------------------------------- fuentes


class SourceCreate(_InputSchema):
    name: NonEmptyStr
    type: SourceType
    feeds: list[FeedCreate] = Field(default_factory=list)
    html_selectors: HtmlSelectors | None = None
    article_selector: NonEmptyStr | None = None

    @model_validator(mode="after")
    def check_html_selectors(self) -> Self:
        validate_selectors_for_type(self.type, self.html_selectors)
        return self


class SourceUpdate(_InputSchema):
    """Campos editables. El tipo no se puede cambiar: se elimina y se crea otra fuente."""

    name: NonEmptyStr | None = None
    html_selectors: HtmlSelectors | None = None
    article_selector: NonEmptyStr | None = None

    @field_validator("name")
    @classmethod
    def name_cannot_be_null(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("El nombre no puede ser null.")
        return value


class SourceResponse(Source):
    """Representación pública de una fuente."""
