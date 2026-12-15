"""Persistencia de la configuración de IA y de los resúmenes."""

from datetime import date

from nexora.core.exceptions import NotFoundError
from nexora.infrastructure.persistence import BaseStorage, Collection
from nexora.modules.ai.models import AI_CONFIG_ID, AIConfig, KeywordSummary


class AIConfigRepository:
    """Un solo registro con id fijo en la colección ai_config."""

    _collection = Collection.AI_CONFIG

    def __init__(self, storage: BaseStorage) -> None:
        self._storage = storage

    def get(self) -> AIConfig:
        """La configuración guardada, o la de por defecto si nunca se configuró."""
        try:
            record = self._storage.get(self._collection, AI_CONFIG_ID)
        except NotFoundError:
            return AIConfig()
        return AIConfig.model_validate({key: value for key, value in record.items() if key != "id"})

    def save(self, config: AIConfig) -> AIConfig:
        record = {"id": AI_CONFIG_ID, **config.model_dump(mode="json")}
        self._storage.replace_all(self._collection, [record])
        return config


class SummaryRepository:
    _collection = Collection.SUMMARIES

    def __init__(self, storage: BaseStorage) -> None:
        self._storage = storage

    def list_by_edition(self, edition: date) -> list[KeywordSummary]:
        records = self._storage.find(self._collection, edition=edition.isoformat())
        return [KeywordSummary.model_validate(record) for record in records]

    def add_many(self, summaries: list[KeywordSummary]) -> None:
        if not summaries:
            return
        records = self._storage.list_all(self._collection)
        self._storage.replace_all(
            self._collection, records + [summary.model_dump(mode="json") for summary in summaries]
        )

    def delete_edition(self, edition: date) -> int:
        iso = edition.isoformat()
        records = self._storage.list_all(self._collection)
        kept = [record for record in records if record.get("edition") != iso]
        if len(kept) != len(records):
            self._storage.replace_all(self._collection, kept)
        return len(records) - len(kept)
