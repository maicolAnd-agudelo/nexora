"""Tipos comunes de la lectura de feeds."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol

from nexora.core.exceptions import NexoraError


class FeedFetchError(NexoraError):
    """No se pudo descargar o interpretar un feed."""


@dataclass(frozen=True)
class FeedEntry:
    """Una noticia tal como viene en el feed, ya limpia de HTML."""

    title: str | None
    link: str | None
    description: str | None
    published_at: datetime | None  # Siempre en UTC cuando existe.
    categories: list[str] = field(default_factory=list)


class FeedReader(Protocol):
    async def read(self, url: str) -> list[FeedEntry]:
        """Descarga e interpreta un feed. Lanza FeedFetchError si falla."""
        ...
