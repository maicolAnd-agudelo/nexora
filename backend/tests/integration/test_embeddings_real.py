"""Prueba con el modelo real. Se salta salvo que NEXORA_RUN_MODEL_TESTS=1.

La primera ejecución descarga el modelo (cientos de MB).
"""

import os

import pytest

from nexora.core.config import get_settings
from nexora.infrastructure.embeddings import cosine_similarities, load_embedder

pytestmark = pytest.mark.skipif(
    os.environ.get("NEXORA_RUN_MODEL_TESTS") != "1",
    reason="Define NEXORA_RUN_MODEL_TESTS=1 para probar con el modelo real.",
)


def test_related_headline_is_closer_than_unrelated() -> None:
    embedder = load_embedder(get_settings().embeddings_model)
    query = embedder.embed_queries(["tenis"])[0]
    passages = embedder.embed_passages(
        [
            "Camila Osorio avanza a cuartos de final del torneo de Wimbledon",
            "El Banco de la República mantiene estable la tasa de interés",
        ]
    )

    related, unrelated = cosine_similarities(query, passages)
    assert related > unrelated
