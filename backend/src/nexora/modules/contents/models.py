"""Texto completo de una noticia, descargado para el modo IA."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from nexora.core.ids import new_id

# selector / jsonld / trafilatura: se extrajo el texto de la página.
# description: no se pudo; se usa la descripción del RSS (o el título) como respaldo.
type ContentMethod = Literal["selector", "jsonld", "trafilatura", "description"]


class ArticleContent(BaseModel):
    """Uno por URL y edición: se descarga una sola vez aunque lo usen varios usuarios.

    Guarda el selector del medio y la versión del extractor con que se obtuvo: si el
    administrador cambia el selector o el extractor mejora, el texto se vuelve a descargar.
    Los registros anteriores a estos campos quedan con selector None y versión 0.
    """

    id: str = Field(default_factory=new_id)
    edition: date
    url: str
    text: str
    method: ContentMethod
    partial: bool  # True si no es la noticia completa.
    selector: str | None = None
    extractor_version: int = 0
    error: str | None = None
    fetched_at: datetime
