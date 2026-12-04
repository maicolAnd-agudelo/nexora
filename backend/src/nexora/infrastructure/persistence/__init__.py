"""Capa de persistencia de Nexora."""

from functools import lru_cache

from nexora.core.config import get_settings
from nexora.infrastructure.persistence.base import BaseStorage, Record
from nexora.infrastructure.persistence.collections import Collection
from nexora.infrastructure.persistence.json_storage import JSONStorage

__all__ = ["BaseStorage", "Collection", "JSONStorage", "Record", "get_storage"]


@lru_cache
def get_storage() -> BaseStorage:
    """Instancia única del almacenamiento configurado."""
    return JSONStorage(get_settings().data_dir)
