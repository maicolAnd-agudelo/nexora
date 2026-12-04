"""Entidad Source tal como se almacena."""

from datetime import datetime
from typing import Self

from pydantic import BaseModel, Field, model_validator

from nexora.core.enums import SourceType
from nexora.core.ids import new_id
from nexora.core.types import NonEmptyStr

__all__ = ["Feed", "HtmlSelectors", "NonEmptyStr", "Source", "validate_selectors_for_type"]


class HtmlSelectors(BaseModel):
    """Selectores CSS para extraer titulares de una página de listado."""

    item: NonEmptyStr
    title: NonEmptyStr
    link: NonEmptyStr
    date: NonEmptyStr
    description: NonEmptyStr | None = None


class Feed(BaseModel):
    """Un feed RSS o una página de listado de una sección del medio."""

    id: str = Field(default_factory=new_id)
    url: str
    section: NonEmptyStr | None = None
    enabled: bool = True


def validate_selectors_for_type(
    source_type: SourceType, html_selectors: HtmlSelectors | None
) -> None:
    if source_type == SourceType.HTML and html_selectors is None:
        raise ValueError("Las fuentes 'html' requieren html_selectors.")
    if source_type == SourceType.RSS and html_selectors is not None:
        raise ValueError("Las fuentes 'rss' no admiten html_selectors.")


class Source(BaseModel):
    """Un medio de comunicación con sus feeds."""

    id: str = Field(default_factory=new_id)
    name: NonEmptyStr
    type: SourceType
    enabled: bool = True
    feeds: list[Feed] = Field(default_factory=list)
    html_selectors: HtmlSelectors | None = None
    article_selector: NonEmptyStr | None = None
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="after")
    def check_html_selectors(self) -> Self:
        validate_selectors_for_type(self.type, self.html_selectors)
        return self
