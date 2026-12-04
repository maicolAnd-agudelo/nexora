"""Lectura de feeds RSS y Atom."""

import time
from datetime import UTC, datetime
from typing import Any

import feedparser
import httpx2

from nexora.infrastructure.feeds.models import FeedEntry, FeedFetchError
from nexora.infrastructure.feeds.text import html_to_text


def parse_feed(content: bytes, content_type: str | None = None) -> list[FeedEntry]:
    """Interpreta el contenido de un feed. Función pura: no hace peticiones."""
    headers = {"content-type": content_type} if content_type else {}
    parsed = feedparser.parse(content, response_headers=headers)

    # feedparser tolera feeds mal formados; solo se considera error si no obtuvo nada.
    if not parsed.entries and parsed.get("bozo"):
        raise FeedFetchError(
            f"El contenido no es un feed válido ({parsed.get('bozo_exception')})."
        )

    return [_to_entry(entry) for entry in parsed.entries]


def _to_entry(entry: Any) -> FeedEntry:
    link = (entry.get("link") or "").strip() or None
    categories = [
        tag["term"].strip() for tag in entry.get("tags", []) if (tag.get("term") or "").strip()
    ]
    return FeedEntry(
        title=html_to_text(entry.get("title")),
        link=link,
        description=html_to_text(entry.get("summary")),
        published_at=_to_datetime(entry.get("published_parsed") or entry.get("updated_parsed")),
        categories=categories,
    )


def _to_datetime(value: time.struct_time | None) -> datetime | None:
    # feedparser entrega las fechas ya convertidas a UTC.
    if value is None:
        return None
    return datetime(*value[:6], tzinfo=UTC)


class RssReader:
    """Descarga feeds con httpx2 e interpreta su contenido con parse_feed."""

    def __init__(self, client: httpx2.AsyncClient) -> None:
        self._client = client

    async def read(self, url: str) -> list[FeedEntry]:
        try:
            response = await self._client.get(url)
            response.raise_for_status()
        except httpx2.TimeoutException as exc:
            raise FeedFetchError("Tiempo de espera agotado al descargar el feed.") from exc
        except httpx2.HTTPStatusError as exc:
            raise FeedFetchError(
                f"El servidor respondió HTTP {exc.response.status_code}."
            ) from exc
        except httpx2.HTTPError as exc:
            raise FeedFetchError(f"No se pudo descargar el feed: {exc}") from exc

        return parse_feed(response.content, response.headers.get("content-type"))