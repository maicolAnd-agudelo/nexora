"""Recolección de titulares desde las fuentes RSS."""

import asyncio
from collections.abc import Callable
from datetime import date, datetime, timedelta

from nexora.core.clock import utc_now
from nexora.core.config import Settings
from nexora.core.editions import EditionWindow, current_edition, edition_window
from nexora.core.enums import SourceType
from nexora.core.exceptions import ConflictError, ValidationFailedError
from nexora.infrastructure.feeds import FeedEntry, FeedFetchError, FeedReader
from nexora.modules.articles.models import Article
from nexora.modules.articles.repository import ArticleRepository
from nexora.modules.scraping.models import (
    DiscardReason,
    FeedRunResult,
    FeedStatus,
    RunKind,
    RunStatus,
    ScrapingRun,
)
from nexora.modules.scraping.repository import ScrapingRunRepository
from nexora.modules.scraping.schemas import FeedPreview, PreviewItem, SourcePreview
from nexora.modules.scraping.urls import normalize_url
from nexora.modules.sources.models import Feed, Source
from nexora.modules.sources.repository import SourceRepository

type FeedOutcome = list[FeedEntry] | FeedFetchError

# Una sola recolección a la vez por proceso: evita que dos ejecuciones pisen articles.json.
_collection_lock = asyncio.Lock()


def classify_entry(entry: FeedEntry, window: EditionWindow) -> DiscardReason | None:
    """Devuelve el motivo de descarte, o None si la noticia se acepta."""
    if not entry.title or not entry.link or not entry.link.startswith(("http://", "https://")):
        return DiscardReason.INVALID
    if entry.published_at is None:
        return DiscardReason.NO_DATE
    if not window.contains(entry.published_at):
        return DiscardReason.OUT_OF_WINDOW
    return None


def sections_for(entry: FeedEntry, feed: Feed) -> list[str]:
    """La sección configurada en el feed tiene prioridad sobre las categorías del RSS."""
    if feed.section:
        return [feed.section]
    return entry.categories[:1]


def _merge_sections(current: list[str], extra: list[str]) -> list[str]:
    merged = list(current)
    for section in extra:
        if section not in merged:
            merged.append(section)
    return merged


def _overall_status(results: list[FeedRunResult]) -> RunStatus:
    errors = sum(result.status == FeedStatus.ERROR for result in results)
    if errors == 0:
        return RunStatus.SUCCESS
    if errors == len(results):
        return RunStatus.FAILED
    return RunStatus.PARTIAL


class CollectionService:
    def __init__(
        self,
        sources: SourceRepository,
        articles: ArticleRepository,
        runs: ScrapingRunRepository,
        reader: FeedReader,
        settings: Settings,
        now: Callable[[], datetime] = utc_now,
    ) -> None:
        self._sources = sources
        self._articles = articles
        self._runs = runs
        self._reader = reader
        self._settings = settings
        self._now = now

    # --------------------------------------------------------------- recolección

    async def collect_current_edition(self) -> ScrapingRun:
        return await self.collect(current_edition(self._settings, self._now()))

    async def collect(self, edition: date) -> ScrapingRun:
        """Recolecta titulares para `edition`. Solo acepta noticias de su ventana."""
        if _collection_lock.locked():
            raise ConflictError("Ya hay una recolección en curso.")
        async with _collection_lock:
            return await self._collect(edition)

    async def _collect(self, edition: date) -> ScrapingRun:
        started_at = self._now()
        window = edition_window(self._settings, edition)

        targets = [
            (source, feed)
            for source in self._sources.list_all()
            if source.enabled and source.type == SourceType.RSS
            for feed in source.feeds
            if feed.enabled
        ]
        outcomes = await self._read_all([feed.url for _, feed in targets])

        articles_by_url = {
            article.url: article for article in self._articles.list_by_edition(edition)
        }
        results = [
            self._merge(source, feed, outcome, window, edition, articles_by_url)
            for (source, feed), outcome in zip(targets, outcomes, strict=True)
        ]
        self._articles.replace_edition(edition, list(articles_by_url.values()))

        run = ScrapingRun(
            kind=RunKind.COLLECTION,
            edition=edition,
            started_at=started_at,
            finished_at=self._now(),
            status=_overall_status(results),
            feeds=results,
        )
        self._runs.add(run)
        retention = timedelta(days=self._settings.scraping_runs_retention_days)
        self._runs.prune(older_than=run.started_at - retention)
        return run

    def _merge(
        self,
        source: Source,
        feed: Feed,
        outcome: FeedOutcome,
        window: EditionWindow,
        edition: date,
        articles_by_url: dict[str, Article],
    ) -> FeedRunResult:
        result = FeedRunResult(
            source_id=source.id,
            source_name=source.name,
            feed_id=feed.id,
            feed_url=feed.url,
        )
        if isinstance(outcome, FeedFetchError):
            result.status = FeedStatus.ERROR
            result.error = str(outcome)
            return result

        result.found = len(outcome)
        collected_at = self._now()

        for entry in outcome:
            reason = classify_entry(entry, window)
            if reason is not None:
                result.discarded[reason.value] = result.discarded.get(reason.value, 0) + 1
                continue

            url = normalize_url(entry.link)
            sections = sections_for(entry, feed)
            existing = articles_by_url.get(url)

            if existing is None:
                articles_by_url[url] = Article(
                    edition=edition,
                    url=url,
                    title=entry.title,
                    description=entry.description,
                    published_at=entry.published_at,
                    source_id=source.id,
                    source_name=source.name,
                    sections=sections,
                    collected_at=collected_at,
                )
                result.new += 1
            else:
                existing.sections = _merge_sections(existing.sections, sections)
                result.duplicates += 1

        return result

    # ------------------------------------------------------------- vista previa

    async def preview(self, source_id: str) -> SourcePreview:
        """Lee los feeds de una fuente y muestra qué se aceptaría, sin guardar nada."""
        source = self._sources.get(source_id)
        if source.type != SourceType.RSS:
            raise ValidationFailedError(
                "La vista previa todavía solo está disponible para fuentes 'rss'."
            )

        edition = current_edition(self._settings, self._now())
        window = edition_window(self._settings, edition)
        outcomes = await self._read_all([feed.url for feed in source.feeds])

        feeds: list[FeedPreview] = []
        for feed, outcome in zip(source.feeds, outcomes, strict=True):
            if isinstance(outcome, FeedFetchError):
                feeds.append(
                    FeedPreview(
                        feed_id=feed.id,
                        feed_url=feed.url,
                        section=feed.section,
                        status=FeedStatus.ERROR,
                        error=str(outcome),
                    )
                )
                continue

            items = []
            for entry in outcome:
                reason = classify_entry(entry, window)
                items.append(
                    PreviewItem(
                        title=entry.title,
                        url=entry.link
                        if reason == DiscardReason.INVALID
                        else normalize_url(entry.link),
                        published_at=entry.published_at,
                        sections=sections_for(entry, feed),
                        accepted=reason is None,
                        discard_reason=reason,
                    )
                )
            feeds.append(
                FeedPreview(
                    feed_id=feed.id,
                    feed_url=feed.url,
                    section=feed.section,
                    status=FeedStatus.OK,
                    items=items,
                )
            )

        return SourcePreview(
            source_id=source.id,
            source_name=source.name,
            edition=edition,
            window_start=window.start,
            window_end=window.end,
            feeds=feeds,
        )

    # ------------------------------------------------------------------ lectura

    async def _read_all(self, urls: list[str]) -> list[FeedOutcome]:
        """Lee varios feeds en paralelo. Un feed que falla no detiene a los demás."""
        semaphore = asyncio.Semaphore(self._settings.scraping_max_concurrency)

        async def read(url: str) -> FeedOutcome:
            async with semaphore:
                try:
                    return await self._reader.read(url)
                except FeedFetchError as exc:
                    return exc

        return list(await asyncio.gather(*(read(url) for url in urls)))
