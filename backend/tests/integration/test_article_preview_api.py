"""Pruebas de la vista previa de extracción de una noticia, con un servidor falso."""

from collections.abc import Iterator
from typing import Any

import httpx2
import pytest
from fastapi.testclient import TestClient

from nexora.core.clock import utc_now
from nexora.core.enums import SourceType
from nexora.infrastructure.persistence import BaseStorage, Collection
from nexora.modules.contents.dependencies import get_http_client
from nexora.modules.sources.models import Source

NEWS_URL = "https://medio.example.com/nota"
MISSING_URL = "https://medio.example.com/no-existe"

PARAGRAPH = (
    "La final masculina de Wimbledon se definió en cinco sets después de casi cuatro horas "
    "de juego, en un partido que mantuvo en vilo a los aficionados del All England Club."
)
NEWS_HTML = f"""
<html><head><title>Nota</title></head><body>
<div class="cookies">Usamos cookies.</div>
<article class="nota">
  <div class="parrafo">{PARAGRAPH}</div>
  <aside class="relacionada">Lea también: otra noticia.</aside>
  <div class="parrafo">El campeón levantó su segundo título en Londres y se consolidó como
  el número uno del mundo, con una temporada en la que también ganó dos Masters.</div>
</article>
</body></html>
"""


@pytest.fixture
def pages(client: TestClient) -> Iterator[None]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if str(request.url) == NEWS_URL:
            return httpx2.Response(200, text=NEWS_HTML)
        return httpx2.Response(404, text="No encontrada")

    fake_client = httpx2.AsyncClient(transport=httpx2.MockTransport(handler))
    overrides = client.app.dependency_overrides  # type: ignore[attr-defined]
    overrides[get_http_client] = lambda: fake_client
    yield
    overrides.pop(get_http_client, None)


def add_source(storage: BaseStorage, article_selector: str | None) -> str:
    now = utc_now()
    source = Source(
        name="Medio",
        type=SourceType.RSS,
        article_selector=article_selector,
        created_at=now,
        updated_at=now,
    )
    storage.insert(Collection.SOURCES, source.model_dump(mode="json"))
    return source.id


def preview(client: TestClient, source_id: str, url: str) -> dict[str, Any]:
    response = client.post(f"/sources/{source_id}/article-preview", json={"url": url})
    assert response.status_code == 200, response.text
    return response.json()


def test_preview_uses_the_source_selector(
    client: TestClient, storage: BaseStorage, pages: None
) -> None:
    source_id = add_source(storage, ".nota .parrafo")

    result = preview(client, source_id, NEWS_URL)

    assert result["method"] == "selector"
    assert result["status_code"] == 200
    assert result["text"].startswith("La final masculina")
    assert "Lea también" not in result["text"]
    assert result["chars"] == len(result["text"])


def test_preview_without_selector_uses_trafilatura(
    client: TestClient, storage: BaseStorage, pages: None
) -> None:
    source_id = add_source(storage, None)

    result = preview(client, source_id, NEWS_URL)

    assert result["method"] == "trafilatura"
    assert "cinco sets" in result["text"]


def test_preview_reports_download_errors(
    client: TestClient, storage: BaseStorage, pages: None
) -> None:
    source_id = add_source(storage, ".nota .parrafo")

    result = preview(client, source_id, MISSING_URL)

    assert result["method"] is None
    assert result["status_code"] == 404
    assert "No se pudo descargar" in result["error"]


def test_preview_unknown_source_returns_404(client: TestClient, pages: None) -> None:
    response = client.post("/sources/no-existe/article-preview", json={"url": NEWS_URL})
    assert response.status_code == 404
