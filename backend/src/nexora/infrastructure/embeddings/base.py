"""Contrato común de los generadores de embeddings."""

from collections.abc import Callable, Sequence
from typing import Protocol

import numpy as np


class BaseEmbedder(Protocol):
    """Convierte textos en vectores. Cada fila del resultado corresponde a un texto."""

    @property
    def model_name(self) -> str: ...

    def embed_queries(self, texts: Sequence[str]) -> np.ndarray:
        """Vectores de textos de búsqueda (las palabras clave)."""
        ...

    def embed_passages(self, texts: Sequence[str]) -> np.ndarray:
        """Vectores de los textos donde se busca (los titulares)."""
        ...


type EmbedderProvider = Callable[[str], BaseEmbedder]
