"""Persistencia del texto completo de las noticias."""

from datetime import date

from nexora.infrastructure.persistence import BaseStorage, Collection
from nexora.modules.contents.models import ArticleContent


class ArticleContentRepository:
    _collection = Collection.ARTICLE_CONTENTS

    def __init__(self, storage: BaseStorage) -> None:
        self._storage = storage

    def list_by_edition(self, edition: date) -> list[ArticleContent]:
        records = self._storage.find(self._collection, edition=edition.isoformat())
        return [ArticleContent.model_validate(record) for record in records]

    def add_many(self, contents: list[ArticleContent]) -> None:
        if not contents:
            return
        records = self._storage.list_all(self._collection)
        self._storage.replace_all(
            self._collection, records + [content.model_dump(mode="json") for content in contents]
        )

    def delete_edition(self, edition: date) -> int:
        iso = edition.isoformat()
        records = self._storage.list_all(self._collection)
        kept = [record for record in records if record.get("edition") != iso]
        if len(kept) != len(records):
            self._storage.replace_all(self._collection, kept)
        return len(records) - len(kept)
