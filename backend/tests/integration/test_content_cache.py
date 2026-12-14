"""Pruebas de la caché del texto completo: se reutiliza solo con el mismo selector."""

import asyncio
from datetime import date
from types import SimpleNamespace

import httpx2

from nexora.core.clock import utc_now
from nexora.core.enums import SourceType
from nexora.infrastructure.extraction import EXTRACTOR_VERSION
from nexora.infrastructure.persistence import BaseStorage, Collection
from nexora.modules.articles.models import Article
from nexora.modules.contents.models import ArticleContent
from nexora.modules.contents.repository import ArticleContentRepository
from nexora.modules.contents.service import ContentService
from nexora.modules.sources.models import Source
from nexora.modules.sources.repository import SourceRepository

EDITION = date(2026, 12, 14)
NEWS_URL = "https://medio.example.com/nota"
TITLE = "La final se definirá en Bucaramanga"

PARAGRAPHS = [
    "Atlético Bucaramanga venció dos goles por cero a Independiente Santa Fe en el partido "
    "de ida de la final, disputado en el estadio El Campín ante más de treinta mil personas.",
    "El partido de vuelta se jugará el miércoles en el estadio Américo Montanini, donde el "
    "equipo santandereano buscará administrar la ventaja para conseguir el título.",
]
NEWS_HTML = f"""
<html><head><title>{TITLE}</title></head><body>
<article>
  <h1>{TITLE}</h1>
  <div class="cuerpo"><p class="parrafo">{PARAGRAPHS[0]}</p>
  <p class="parrafo">{PARAGRAPHS[1]}</p></div>
</article>
</body></html>
"""


class CountingPages:
    """Servidor falso que cuenta cuántas veces se descarga la noticia."""

    def __init__(self) -> None:
        self.downloads = 0

    def client(self) -> httpx2.AsyncClient:
        def handler(request: httpx2.Request) -> httpx2.Response:
            self.downloads += 1
            return httpx2.Response(200, text=NEWS_HTML)

        return httpx2.AsyncClient(transport=httpx2.MockTransport(handler))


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


def make_article(source_id: str) -> Article:
    return Article(
        id="articulo-1",
        edition=EDITION,
        url=NEWS_URL,
        title=TITLE,
        description="Bucaramanga ganó la ida de la final.",
        published_at=utc_now(),
        source_id=source_id,
        source_name="Medio",
        sections=["Deportes"],
        collected_at=utc_now(),
    )


def fetch(storage: BaseStorage, pages: CountingPages, article: Article) -> ArticleContent:
    async def run() -> dict[str, ArticleContent]:
        async with pages.client() as client:
            service = ContentService(
                sources=SourceRepository(storage),
                contents=ArticleContentRepository(storage),
                client=client,
                settings=SimpleNamespace(scraping_max_concurrency=2),  # type: ignore[arg-type]
            )
            return await service.fetch(EDITION, [article])

    return asyncio.run(run())[article.id]


def stored(storage: BaseStorage) -> list[ArticleContent]:
    return ArticleContentRepository(storage).list_by_edition(EDITION)


def test_same_selector_reuses_the_stored_text(storage: BaseStorage) -> None:
    source_id = add_source(storage, ".cuerpo .parrafo")
    pages = CountingPages()
    article = make_article(source_id)

    first = fetch(storage, pages, article)
    second = fetch(storage, pages, article)

    assert pages.downloads == 1
    assert first.method == second.method == "selector"
    assert second.selector == ".cuerpo .parrafo"
    assert second.extractor_version == EXTRACTOR_VERSION


def test_changing_the_selector_downloads_again_and_replaces(storage: BaseStorage) -> None:
    source_id = add_source(storage, ".no-existe")
    pages = CountingPages()
    article = make_article(source_id)

    first = fetch(storage, pages, article)
    storage.update(Collection.SOURCES, source_id, {"article_selector": ".cuerpo .parrafo"})
    second = fetch(storage, pages, article)

    assert pages.downloads == 2
    assert first.method == "trafilatura"
    assert second.method == "selector"
    [content] = stored(storage)  # Reemplazado, no duplicado.
    assert content.selector == ".cuerpo .parrafo"


def test_old_records_without_selector_are_refreshed(storage: BaseStorage) -> None:
    source_id = add_source(storage, ".cuerpo .parrafo")
    pages = CountingPages()
    # Registro guardado antes de que existiera el campo `selector`.
    storage.insert(
        Collection.ARTICLE_CONTENTS,
        {
            "id": "viejo",
            "edition": EDITION.isoformat(),
            "url": NEWS_URL,
            "text": "Aviso de cookies y un chat. " * 20,
            "method": "trafilatura",
            "partial": False,
            "error": None,
            "fetched_at": utc_now().isoformat(),
        },
    )

    content = fetch(storage, pages, make_article(source_id))

    assert pages.downloads == 1
    assert content.method == "selector"
    assert "cookies" not in content.text
    assert len(stored(storage)) == 1


def test_sources_without_selector_reuse_old_records(storage: BaseStorage) -> None:
    source_id = add_source(storage, None)
    pages = CountingPages()
    article = make_article(source_id)

    fetch(storage, pages, article)
    fetch(storage, pages, article)

    assert pages.downloads == 1


def test_texts_from_an_older_extractor_are_refreshed(storage: BaseStorage) -> None:
    source_id = add_source(storage, ".cuerpo .parrafo")
    pages = CountingPages()
    # Mismo selector, pero extraído con una versión anterior del extractor.
    old = ArticleContent(
        edition=EDITION,
        url=NEWS_URL,
        text="Texto extraído con el extractor anterior. " * 10,
        method="trafilatura",
        partial=False,
        selector=".cuerpo .parrafo",
        extractor_version=EXTRACTOR_VERSION - 1,
        fetched_at=utc_now(),
    )
    storage.insert(Collection.ARTICLE_CONTENTS, old.model_dump(mode="json"))

    content = fetch(storage, pages, make_article(source_id))

    assert pages.downloads == 1
    assert content.method == "selector"
    assert content.extractor_version == EXTRACTOR_VERSION
    assert len(stored(storage)) == 1
