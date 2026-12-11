"""Persistencia de los procesamientos."""

from datetime import date

from nexora.infrastructure.persistence import BaseStorage, Collection
from nexora.modules.processing.models import ProcessingRun, ProcessingStatus


class ProcessingRunRepository:
    _collection = Collection.PROCESSING_RUNS

    def __init__(self, storage: BaseStorage) -> None:
        self._storage = storage

    def add(self, run: ProcessingRun) -> None:
        self._storage.insert(self._collection, run.model_dump(mode="json"))

    def update(self, run: ProcessingRun) -> None:
        self._storage.update(self._collection, run.id, run.model_dump(mode="json", exclude={"id"}))

    def list_by_edition(self, edition: date) -> list[ProcessingRun]:
        records = self._storage.find(self._collection, edition=edition.isoformat())
        return [ProcessingRun.model_validate(record) for record in records]

    def list_by_status(self, status: ProcessingStatus) -> list[ProcessingRun]:
        records = self._storage.find(self._collection, status=status.value)
        return [ProcessingRun.model_validate(record) for record in records]

    def latest_for(self, edition: date) -> ProcessingRun | None:
        return max(self.list_by_edition(edition), key=lambda run: run.started_at, default=None)

    def list_recent(self, limit: int, edition: date | None = None) -> list[ProcessingRun]:
        records = (
            self._storage.find(self._collection, edition=edition.isoformat())
            if edition is not None
            else self._storage.list_all(self._collection)
        )
        runs = [ProcessingRun.model_validate(record) for record in records]
        return sorted(runs, key=lambda run: run.started_at, reverse=True)[:limit]

    def prune(self, before: date) -> int:
        """Borra los procesamientos de ediciones anteriores a `before`; devuelve cuántos."""
        records = self._storage.list_all(self._collection)
        kept = [record for record in records if date.fromisoformat(record["edition"]) >= before]
        if len(kept) != len(records):
            self._storage.replace_all(self._collection, kept)
        return len(records) - len(kept)
