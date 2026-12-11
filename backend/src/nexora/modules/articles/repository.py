"""Acceso a los titulares almacenados."""

from datetime import date

from nexora.infrastructure.persistence import BaseStorage, Collection
from nexora.modules.articles.models import Article


class ArticleRepository:
    _collection = Collection.ARTICLES

    def __init__(self, storage: BaseStorage) -> None:
        self._storage = storage

    def list_by_edition(self, edition: date) -> list[Article]:
        records = self._storage.find(self._collection, edition=edition.isoformat())
        return [Article.model_validate(record) for record in records]

    def replace_edition(self, edition: date, articles: list[Article]) -> None:
        """Reemplaza los titulares de una edición sin tocar los de otras ediciones."""
        iso = edition.isoformat()
        others = [
            record
            for record in self._storage.list_all(self._collection)
            if record.get("edition") != iso
        ]
        self._storage.replace_all(
            self._collection, others + [article.model_dump(mode="json") for article in articles]
        )

    def delete_edition(self, edition: date) -> int:
        """Borra los titulares de una edición y devuelve cuántos había."""
        count = len(self.list_by_edition(edition))
        if count:
            self.replace_edition(edition, [])
        return count
