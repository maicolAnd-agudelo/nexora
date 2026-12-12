"""Excepciones propias de Nexora.

Las excepciones genéricas (NotFoundError, ConflictError, ValidationFailedError,
AuthenticationError, TooManyAttemptsError) se traducen a respuestas HTTP en
core/error_handlers.py.
"""

import math
from pathlib import Path


class NexoraError(Exception):
    """Error base de la aplicación."""


class NotFoundError(NexoraError):
    """El recurso solicitado no existe (HTTP 404)."""


class ConflictError(NexoraError):
    """La operación choca con datos existentes (HTTP 409)."""


class ValidationFailedError(NexoraError):
    """Los datos no cumplen las reglas del negocio (HTTP 422)."""


class AuthenticationError(NexoraError):
    """Credenciales incorrectas, o token ausente, inválido, expirado o revocado (HTTP 401)."""


class TooManyAttemptsError(NexoraError):
    """Demasiados intentos de inicio de sesión fallidos (HTTP 429)."""

    def __init__(self, retry_after_seconds: int) -> None:
        self.retry_after_seconds = retry_after_seconds
        minutes = max(1, math.ceil(retry_after_seconds / 60))
        super().__init__(
            "Demasiados intentos fallidos. Intenta de nuevo en "
            f"{minutes} minuto{'' if minutes == 1 else 's'}."
        )


class StorageError(NexoraError):
    """Error base de la capa de persistencia."""


class StorageCorruptedError(StorageError):
    """Un archivo de datos no se puede leer o no tiene el formato esperado."""

    def __init__(self, path: Path, reason: str) -> None:
        self.path = path
        self.reason = reason
        super().__init__(
            f"No se puede leer {path}: {reason}. El archivo no se modificará para no perder datos."
        )


class RecordNotFoundError(StorageError, NotFoundError):
    """No existe un registro con el id indicado."""

    def __init__(self, collection: str, record_id: str) -> None:
        self.collection = collection
        self.record_id = record_id
        super().__init__(f"No existe el registro {record_id!r} en {collection!r}.")


class DuplicateRecordError(StorageError, ConflictError):
    """Ya existe un registro con el mismo id."""

    def __init__(self, collection: str, record_id: str) -> None:
        self.collection = collection
        self.record_id = record_id
        super().__init__(f"Ya existe el registro {record_id!r} en {collection!r}.")
