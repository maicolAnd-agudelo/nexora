"""Descarga y extracción del texto completo de las noticias."""

import asyncio
from collections.abc import Callable, Sequence
from datetime import date, datetime
from enum import Enum
from typing import Final, Literal

import httpx2

from nexora.core.clock import utc_now
from nexora.core.config import Settings
from nexora.infrastructure.extraction import EXTRACTOR_VERSION, extract_article
from nexora.modules.articles.models import Article
from nexora.modules.contents.models import ArticleContent
from nexora.modules.contents.repository import ArticleContentRepository
from nexora.modules.contents.schemas import ArticlePreview
from nexora.modules.sources.repository import SourceRepository

NOT_FOUND = "No se encontró el texto de la noticia en la página."


class _Saved(Enum):
    SELECTOR = "saved"


SAVED_SELECTOR: Final = _Saved.SELECTOR
"""Valor por defecto de ``preview``: usar el article_selector guardado del medio."""


class ContentService:
    def __init__(
        self,
        sources: SourceRepository,
        contents: ArticleContentRepository,
        client: httpx2.AsyncClient,
        settings: Settings,
        now: Callable[[], datetime] = utc_now,
    ) -> None:
        self._sources = sources
        self._contents = contents
        self._client = client
        self._settings = settings
        self._now = now

    async def fetch(self, edition: date, articles: Sequence[Article]) -> dict[str, ArticleContent]:
        """Texto completo por id de titular. Cada URL se descarga una sola vez por edición.

        Lo guardado se reutiliza solo si se extrajo con el selector actual del medio y con la
        versión actual del extractor; si no, se descarga de nuevo y se reemplaza.
        """
        stored = {content.url: content for content in self._contents.list_by_edition(edition)}
        selectors = {source.id: source.article_selector for source in self._sources.list_all()}

        reusable: dict[str, ArticleContent] = {}
        missing: dict[str, Article] = {}
        for article in articles:
            content = stored.get(article.url)
            if content is not None and self._is_current(content, selectors.get(article.source_id)):
                reusable[article.url] = content
            else:
                missing.setdefault(article.url, article)

        semaphore = asyncio.Semaphore(self._settings.scraping_max_concurrency)

        async def download(article: Article) -> ArticleContent:
            async with semaphore:
                return await self._download(edition, article, selectors.get(article.source_id))

        new = await asyncio.gather(*(download(article) for article in missing.values()))
        self._contents.replace_many(list(new))

        by_url = reusable | {content.url: content for content in new}
        return {article.id: by_url[article.url] for article in articles}

    async def preview(
        self,
        source_id: str,
        url: str,
        selector: str | None | Literal[_Saved.SELECTOR] = SAVED_SELECTOR,
    ) -> ArticlePreview:
        """Prueba la extracción de una URL, sin guardar nada.

        Por defecto usa el selector guardado del medio; con ``selector`` se prueba otro (o
        ninguno, con None) sin cambiar el medio. Sin el titular del RSS, el recorte por título
        usa el título de la propia página.
        """
        source = self._sources.get(source_id)
        saved = source.article_selector
        if selector is SAVED_SELECTOR:
            selector = saved
        status_code: int | None = None
        try:
            response = await self._client.get(url)
            status_code = response.status_code
            response.raise_for_status()
        except httpx2.HTTPError as exc:
            return ArticlePreview(
                source_id=source_id,
                url=url,
                selector=selector,
                saved_selector=saved,
                status_code=status_code,
                method=None,
                partial=False,
                chars=0,
                text="",
                error=f"No se pudo descargar la página: {exc}",
            )

        extracted = await asyncio.to_thread(extract_article, response.text, selector)
        return ArticlePreview(
            source_id=source_id,
            url=url,
            selector=selector,
            saved_selector=saved,
            status_code=status_code,
            method=extracted.method if extracted else None,
            partial=extracted.partial if extracted else False,
            chars=len(extracted.text) if extracted else 0,
            text=extracted.text if extracted else "",
            error=None if extracted else NOT_FOUND,
        )

    # ------------------------------------------------------------------ privados

    @staticmethod
    def _is_current(content: ArticleContent, selector: str | None) -> bool:
        """Si el texto guardado se obtuvo con el selector y el extractor actuales."""
        return content.selector == selector and content.extractor_version == EXTRACTOR_VERSION

    async def _download(
        self, edition: date, article: Article, selector: str | None
    ) -> ArticleContent:
        try:
            response = await self._client.get(article.url)
            response.raise_for_status()
        except httpx2.HTTPError as exc:
            return self._fallback(
                edition, article, selector, f"No se pudo descargar la página: {exc}"
            )

        extracted = await asyncio.to_thread(extract_article, response.text, selector, article.title)
        if extracted is None:
            return self._fallback(edition, article, selector, NOT_FOUND)
        return ArticleContent(
            edition=edition,
            url=article.url,
            text=extracted.text,
            method=extracted.method,
            partial=extracted.partial,
            selector=selector,
            extractor_version=EXTRACTOR_VERSION,
            fetched_at=self._now(),
        )

    def _fallback(
        self, edition: date, article: Article, selector: str | None, error: str
    ) -> ArticleContent:
        """Sin texto completo: se usa la descripción del RSS, o el título si no hay."""
        return ArticleContent(
            edition=edition,
            url=article.url,
            text=article.description or article.title,
            method="description",
            partial=True,
            selector=selector,
            extractor_version=EXTRACTOR_VERSION,
            error=error,
            fetched_at=self._now(),
        )
