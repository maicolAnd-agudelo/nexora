"""Excepciones propias de Nexora."""

from pathlib import Path


class NexoraError(Exception):
    """Error base de la aplicación."""

class StorageError(NexoraError):
    """Error base de la capa de persistencia."""


class StorageCorruptedError(StorageError):
    """Un archivo de datos no se puede leer o no tiene el formato esperado."""

    def __init__(self, path: Path, reason: str) -> None:
        self.path = path
        self.reason = reason
        super().__init__(
            f"No se puede leer {path}: {reason}. "
            "El archivo no se modificará para no perder datos."
        )


class RecordNotFoundError(StorageError):
    """No existe un registro con el id indicado."""

    def __init__(self, collection: str, record_id: str) -> None:
        self.collection = collection
        self.record_id = record_id
        super().__init__(f"No existe el registro {record_id!r} en {collection!r}.")


class DuplicateRecordError(StorageError):
    """Ya existe un registro con el mismo id."""

    def __init__(self, collection: str, record_id: str) -> None:
        self.collection = collection
        self.record_id = record_id
        super().__init__(f"Ya existe el registro {record_id!r} en {collection!r}.")