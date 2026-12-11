"""Persistencia de los registros de envío."""

from datetime import date

from nexora.infrastructure.persistence import BaseStorage, Collection
from nexora.modules.deliveries.models import Delivery


class DeliveryRepository:
    _collection = Collection.DELIVERIES

    def __init__(self, storage: BaseStorage) -> None:
        self._storage = storage

    def list_by_edition(self, edition: date) -> list[Delivery]:
        records = self._storage.find(self._collection, edition=edition.isoformat())
        return [Delivery.model_validate(record) for record in records]

    def replace_edition(self, edition: date, deliveries: list[Delivery]) -> None:
        """Reemplaza los registros de una edición y conserva los de las demás."""
        iso = edition.isoformat()
        others = [
            record
            for record in self._storage.list_all(self._collection)
            if record.get("edition") != iso
        ]
        self._storage.replace_all(
            self._collection,
            others + [delivery.model_dump(mode="json") for delivery in deliveries],
        )

    def prune(self, before: date) -> int:
        """Borra los registros de ediciones anteriores a `before`; devuelve cuántos."""
        records = self._storage.list_all(self._collection)
        kept = [record for record in records if date.fromisoformat(record["edition"]) >= before]
        if len(kept) != len(records):
            self._storage.replace_all(self._collection, kept)
        return len(records) - len(kept)
