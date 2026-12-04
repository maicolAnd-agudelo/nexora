"""Acceso a las ejecuciones registradas."""

from datetime import datetime

from nexora.infrastructure.persistence import BaseStorage, Collection
from nexora.modules.scraping.models import ScrapingRun


class ScrapingRunRepository:
    _collection = Collection.SCRAPING_RUNS

    def __init__(self, storage: BaseStorage) -> None:
        self._storage = storage

    def add(self, run: ScrapingRun) -> ScrapingRun:
        self._storage.insert(self._collection, run.model_dump(mode="json"))
        return run

    def list_recent(self) -> list[ScrapingRun]:
        runs = [ScrapingRun.model_validate(r) for r in self._storage.list_all(self._collection)]
        return sorted(runs, key=lambda run: run.started_at, reverse=True)

    def prune(self, older_than: datetime) -> int:
        """Elimina las ejecuciones iniciadas antes de `older_than`. Devuelve cuántas borró."""
        runs = [ScrapingRun.model_validate(r) for r in self._storage.list_all(self._collection)]
        kept = [run for run in runs if run.started_at >= older_than]
        if len(kept) != len(runs):
            self._storage.replace_all(
                self._collection, [run.model_dump(mode="json") for run in kept]
            )
        return len(runs) - len(kept)
