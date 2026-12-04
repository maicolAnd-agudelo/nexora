"""Acceso a las fuentes almacenadas."""

from nexora.infrastructure.persistence import BaseStorage, Collection
from nexora.modules.sources.models import Source


class SourceRepository:
    _collection = Collection.SOURCES

    def __init__(self, storage: BaseStorage) -> None:
        self._storage = storage

    def list_all(self) -> list[Source]:
        return [
            Source.model_validate(record) for record in self._storage.list_all(self._collection)
        ]

    def get(self, source_id: str) -> Source:
        return Source.model_validate(self._storage.get(self._collection, source_id))

    def add(self, source: Source) -> Source:
        self._storage.insert(self._collection, source.model_dump(mode="json"))
        return source

    def save(self, source: Source) -> Source:
        self._storage.update(self._collection, source.id, source.model_dump(mode="json"))
        return source

    def delete(self, source_id: str) -> None:
        self._storage.delete(self._collection, source_id)
