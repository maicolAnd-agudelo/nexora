"""Texto completo de una noticia, descargado para el modo IA."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from nexora.core.ids import new_id

# selector / trafilatura: se extrajo el texto de la página.
# description: no se pudo; se usa la descripción del RSS (o el título) como respaldo.
type ContentMethod = Literal["selector", "trafilatura", "description"]


class ArticleContent(BaseModel):
    """Uno por URL y edición: se descarga una sola vez aunque lo usen varios usuarios."""

    id: str = Field(default_factory=new_id)
    edition: date
    url: str
    text: str
    method: ContentMethod
    partial: bool  # True si no es la noticia completa.
    error: str | None = None
    fetched_at: datetime
