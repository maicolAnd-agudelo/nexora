"""Persistencia de los registros de envío."""

from datetime import date

from nexora.infrastructure.persistence import BaseStorage
from nexora.infrastructure.persistence.collections import Collection
from nexora.modules.deliveries.models import Delivery


class DeliveryRepository:
    def __init__(self, storage: BaseStorage) -> None:
        self._storage = storage

    def list_by_edition(self, edition: date) -> list[Delivery]:
        return [delivery for delivery in self._all() if delivery.edition == edition]

    def replace_edition(self, edition: date, deliveries: list[Delivery]) -> None:
        """Reemplaza los registros de una edición y conserva los de las demás."""
        others = [delivery for delivery in self._all() if delivery.edition != edition]
        self._storage.replace_all(
            Collection.DELIVERIES,
            [delivery.model_dump(mode="json") for delivery in [*others, *deliveries]],
        )

    def _all(self) -> list[Delivery]:
        return [
            Delivery.model_validate(record)
            for record in self._storage.list_all(Collection.DELIVERIES)
        ]
