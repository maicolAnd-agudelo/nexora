"""Acceso a scores y coincidencias."""

from datetime import date

from nexora.core.enums import SubscriptionMode
from nexora.infrastructure.persistence import BaseStorage, Collection, Record
from nexora.modules.matching.models import KeywordScore, Match


class MatchingRepository:
    def __init__(self, storage: BaseStorage) -> None:
        self._storage = storage

    def replace(
        self,
        edition: date,
        mode: SubscriptionMode,
        scores: list[KeywordScore],
        matches: list[Match],
    ) -> None:
        """Reemplaza los resultados de un modo en una edición; no toca los demás."""
        self._replace(
            Collection.KEYWORD_SCORES,
            edition,
            mode,
            [score.model_dump(mode="json") for score in scores],
        )
        self._replace(
            Collection.MATCHES,
            edition,
            mode,
            [match.model_dump(mode="json") for match in matches],
        )

    def list_matches(self, edition: date, user_id: str | None = None) -> list[Match]:
        filters: dict[str, str] = {"edition": edition.isoformat()}
        if user_id is not None:
            filters["user_id"] = user_id
        records = self._storage.find(Collection.MATCHES, **filters)
        return [Match.model_validate(record) for record in records]

    def delete_edition(self, edition: date) -> tuple[int, int]:
        """Borra scores y coincidencias de una edición (todos los modos).

        Devuelve cuántos scores y cuántas coincidencias se borraron.
        """
        return (
            self._delete(Collection.KEYWORD_SCORES, edition),
            self._delete(Collection.MATCHES, edition),
        )

    def _replace(
        self,
        collection: Collection,
        edition: date,
        mode: SubscriptionMode,
        records: list[Record],
    ) -> None:
        iso = edition.isoformat()
        others = [
            record
            for record in self._storage.list_all(collection)
            if not (record.get("edition") == iso and record.get("mode") == mode.value)
        ]
        self._storage.replace_all(collection, others + records)

    def _delete(self, collection: Collection, edition: date) -> int:
        iso = edition.isoformat()
        records = self._storage.list_all(collection)
        kept = [record for record in records if record.get("edition") != iso]
        if len(kept) != len(records):
            self._storage.replace_all(collection, kept)
        return len(records) - len(kept)
