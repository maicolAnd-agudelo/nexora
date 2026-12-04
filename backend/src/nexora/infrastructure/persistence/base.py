"""Contrato común de almacenamiento."""

from abc import ABC, abstractmethod
from typing import Any

from nexora.infrastructure.persistence.collections import Collection

type Record = dict[str, Any]


class BaseStorage(ABC):
    """Operaciones de persistencia que usan los repositorios de cada módulo.

    Trabaja con diccionarios para no depender de ninguna entidad del negocio.
    Cada registro tiene un campo `id` (str) único dentro de su colección.
    """

    @abstractmethod
    def initialize(self) -> None:
        """Prepara el almacenamiento: crea lo que falte y valida lo existente."""

    @abstractmethod
    def list_all(self, collection: Collection) -> list[Record]:
        """Devuelve todos los registros de la colección."""

    @abstractmethod
    def find(self, collection: Collection, **filters: Any) -> list[Record]:
        """Devuelve los registros cuyos campos coinciden exactamente con los filtros."""

    @abstractmethod
    def get(self, collection: Collection, record_id: str) -> Record:
        """Devuelve un registro. Lanza RecordNotFoundError si no existe."""

    @abstractmethod
    def insert(self, collection: Collection, record: Record) -> Record:
        """Agrega un registro y lo devuelve con su `id` (se genera si no lo trae).

        Lanza DuplicateRecordError si el id ya existe.
        """

    @abstractmethod
    def update(self, collection: Collection, record_id: str, changes: Record) -> Record:
        """Actualiza los campos indicados y devuelve el registro completo.

        Lanza RecordNotFoundError si no existe. El `id` no se puede cambiar.
        """

    @abstractmethod
    def delete(self, collection: Collection, record_id: str) -> None:
        """Elimina un registro. Lanza RecordNotFoundError si no existe."""

    @abstractmethod
    def replace_all(self, collection: Collection, records: list[Record]) -> None:
        """Reemplaza la colección completa en una sola escritura.

        Lanza DuplicateRecordError si hay ids repetidos.
        """
