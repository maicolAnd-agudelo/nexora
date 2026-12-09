"""Generación de embeddings y similitud."""

from functools import lru_cache

from nexora.core.config import get_settings
from nexora.infrastructure.embeddings.base import BaseEmbedder, EmbedderProvider
from nexora.infrastructure.embeddings.fastembed_embedder import FastEmbedEmbedder
from nexora.infrastructure.embeddings.profiles import (
    SUPPORTED_MODELS,
    ModelProfile,
    get_profile,
)
from nexora.infrastructure.embeddings.similarity import cosine_similarities

__all__ = [
    "SUPPORTED_MODELS",
    "BaseEmbedder",
    "EmbedderProvider",
    "FastEmbedEmbedder",
    "ModelProfile",
    "cosine_similarities",
    "get_profile",
    "load_embedder",
]


@lru_cache
def load_embedder(model_name: str) -> BaseEmbedder:
    """Una instancia por modelo durante toda la vida del proceso."""
    return FastEmbedEmbedder(get_profile(model_name), get_settings().embeddings_cache_dir)
