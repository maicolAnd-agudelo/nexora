"""Cliente HTTP compartido para descargar contenido de los medios."""

import httpx2

from nexora.core.config import Settings


def create_http_client(settings: Settings) -> httpx2.AsyncClient:
    return httpx2.AsyncClient(
        timeout=settings.scraping_timeout_seconds,
        follow_redirects=True,
        headers={"User-Agent": settings.scraping_user_agent},
    )
