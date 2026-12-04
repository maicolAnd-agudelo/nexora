"""Reglas de negocio de las fuentes."""

from typing import Any

from pydantic import ValidationError

from nexora.core.clock import utc_now
from nexora.core.exceptions import ConflictError, NotFoundError, ValidationFailedError
from nexora.modules.sources.models import Feed, Source
from nexora.modules.sources.repository import SourceRepository
from nexora.modules.sources.schemas import FeedCreate, FeedUpdate, SourceCreate, SourceUpdate


class SourceService:
    def __init__(self, repository: SourceRepository) -> None:
        self._repository = repository

    # ------------------------------------------------------------------- fuentes

    def list_sources(self) -> list[Source]:
        return self._repository.list_all()

    def get_source(self, source_id: str) -> Source:
        return self._repository.get(source_id)

    def create_source(self, data: SourceCreate) -> Source:
        self._ensure_name_available(data.name)

        feeds = [
            Feed(url=str(feed.url), section=feed.section, enabled=feed.enabled)
            for feed in data.feeds
        ]
        self._ensure_feed_urls_available([feed.url for feed in feeds])

        now = utc_now()
        source = Source(
            name=data.name,
            type=data.type,
            feeds=feeds,
            html_selectors=data.html_selectors,
            article_selector=data.article_selector,
            created_at=now,
            updated_at=now,
        )
        return self._repository.add(source)

    def update_source(self, source_id: str, data: SourceUpdate) -> Source:
        source = self.get_source(source_id)
        changes = data.model_dump(exclude_unset=True)

        if "name" in changes:
            self._ensure_name_available(changes["name"], exclude_source_id=source_id)

        return self._save(source, changes)

    def delete_source(self, source_id: str) -> None:
        self._repository.delete(source_id)

    def set_source_enabled(self, source_id: str, enabled: bool) -> Source:
        return self._save(self.get_source(source_id), {"enabled": enabled})

    # --------------------------------------------------------------------- feeds

    def add_feed(self, source_id: str, data: FeedCreate) -> Source:
        source = self.get_source(source_id)
        feed = Feed(url=str(data.url), section=data.section, enabled=data.enabled)
        self._ensure_feed_urls_available([feed.url])
        return self._save(source, {"feeds": [*source.feeds, feed]})

    def update_feed(self, source_id: str, feed_id: str, data: FeedUpdate) -> Source:
        source = self.get_source(source_id)
        changes = data.model_dump(exclude_unset=True)

        if "url" in changes:
            changes["url"] = str(changes["url"])
            self._ensure_feed_urls_available([changes["url"]], exclude_feed_id=feed_id)

        return self._replace_feed(source, feed_id, changes)

    def set_feed_enabled(self, source_id: str, feed_id: str, enabled: bool) -> Source:
        return self._replace_feed(self.get_source(source_id), feed_id, {"enabled": enabled})

    def delete_feed(self, source_id: str, feed_id: str) -> Source:
        source = self.get_source(source_id)
        self._find_feed(source, feed_id)
        remaining = [feed for feed in source.feeds if feed.id != feed_id]
        return self._save(source, {"feeds": remaining})

    # ------------------------------------------------------------------ privados

    def _replace_feed(self, source: Source, feed_id: str, changes: dict[str, Any]) -> Source:
        feed = self._find_feed(source, feed_id)
        try:
            updated = Feed.model_validate({**feed.model_dump(), **changes})
        except ValidationError as exc:
            raise ValidationFailedError(_describe(exc)) from exc

        feeds = [updated if item.id == feed_id else item for item in source.feeds]
        return self._save(source, {"feeds": feeds})

    @staticmethod
    def _find_feed(source: Source, feed_id: str) -> Feed:
        for feed in source.feeds:
            if feed.id == feed_id:
                return feed
        raise NotFoundError(f"No existe el feed {feed_id!r} en la fuente {source.id!r}.")

    def _ensure_name_available(self, name: str, exclude_source_id: str | None = None) -> None:
        wanted = name.casefold()
        for source in self._repository.list_all():
            if source.id != exclude_source_id and source.name.casefold() == wanted:
                raise ConflictError(f"Ya existe una fuente llamada {source.name!r}.")

    def _ensure_feed_urls_available(
        self, urls: list[str], exclude_feed_id: str | None = None
    ) -> None:
        if len(urls) != len(set(urls)):
            raise ConflictError("La lista de feeds contiene URLs repetidas.")

        in_use = {
            feed.url: source.name
            for source in self._repository.list_all()
            for feed in source.feeds
            if feed.id != exclude_feed_id
        }
        for url in urls:
            if url in in_use:
                raise ConflictError(
                    f"El feed {url} ya está registrado en la fuente {in_use[url]!r}."
                )

    def _save(self, source: Source, changes: dict[str, Any]) -> Source:
        # Se valida la entidad completa: un cambio no puede dejarla en un estado inválido.
        payload = {**source.model_dump(), **changes, "updated_at": utc_now()}
        try:
            updated = Source.model_validate(payload)
        except ValidationError as exc:
            raise ValidationFailedError(_describe(exc)) from exc
        return self._repository.save(updated)


def _describe(exc: ValidationError) -> str:
    return "; ".join(error["msg"] for error in exc.errors())
