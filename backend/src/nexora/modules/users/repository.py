"""Acceso a los usuarios almacenados."""

from nexora.infrastructure.persistence import BaseStorage, Collection
from nexora.modules.users.models import User


class UserRepository:
    _collection = Collection.USERS

    def __init__(self, storage: BaseStorage) -> None:
        self._storage = storage

    def list_all(self) -> list[User]:
        return [User.model_validate(record) for record in self._storage.list_all(self._collection)]

    def get(self, user_id: str) -> User:
        return User.model_validate(self._storage.get(self._collection, user_id))

    def add(self, user: User) -> User:
        self._storage.insert(self._collection, user.model_dump(mode="json"))
        return user

    def save(self, user: User) -> User:
        self._storage.update(self._collection, user.id, user.model_dump(mode="json"))
        return user

    def delete(self, user_id: str) -> None:
        self._storage.delete(self._collection, user_id)
