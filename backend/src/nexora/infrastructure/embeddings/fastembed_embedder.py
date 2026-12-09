"""Embeddings locales con FastEmbed (ONNX, sin PyTorch)."""

import threading
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from nexora.infrastructure.embeddings.profiles import ModelProfile


class FastEmbedEmbedder:
    """Carga el modelo en el primer uso; la primera vez lo descarga en `cache_dir`."""

    def __init__(self, profile: ModelProfile, cache_dir: Path) -> None:
        self._profile = profile
        self._cache_dir = cache_dir
        self._model = None
        self._lock = threading.Lock()

    @property
    def model_name(self) -> str:
        return self._profile.name

    def embed_queries(self, texts: Sequence[str]) -> np.ndarray:
        return self._embed([self._profile.query_prefix + text for text in texts])

    def embed_passages(self, texts: Sequence[str]) -> np.ndarray:
        return self._embed([self._profile.passage_prefix + text for text in texts])

    def _embed(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, 0), dtype=np.float32)
        return np.vstack(list(self._load().embed(texts)))

    def _load(self):  # noqa: ANN202 - tipo de FastEmbed
        with self._lock:
            if self._model is None:
                # Importación diferida: cargar FastEmbed cuesta tiempo y no se necesita
                # hasta el primer cálculo.
                from fastembed import TextEmbedding

                self._cache_dir.mkdir(parents=True, exist_ok=True)
                self._model = TextEmbedding(
                    model_name=self._profile.name, cache_dir=str(self._cache_dir)
                )
        return self._model
