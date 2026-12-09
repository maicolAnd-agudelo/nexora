"""Configuración global de las pruebas.

pytest carga este archivo antes que los módulos de prueba, así que estas variables
quedan fijadas antes de importar la aplicación. Las variables de entorno tienen
prioridad sobre el .env: las pruebas no dependen de la configuración local ni
escriben en el DATA/ real.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from collections.abc import Callable, Iterator, Sequence
from datetime import date, timedelta
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import pytest

if TYPE_CHECKING:
    from fastapi.testclient import TestClient

    from nexora.infrastructure.persistence import JSONStorage

_TEST_DATA_DIR = tempfile.mkdtemp(prefix="nexora-tests-")

os.environ["APP_ENV"] = "test"
os.environ["APP_TIMEZONE"] = "America/Bogota"
os.environ["DATA_DIR"] = _TEST_DATA_DIR
# Las pruebas no crean el administrador inicial definido en el .env local.
os.environ["INITIAL_ADMIN_EMAIL"] = ""
os.environ["INITIAL_ADMIN_PASSWORD"] = ""


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    shutil.rmtree(_TEST_DATA_DIR, ignore_errors=True)


# ------------------------------------------------------------- almacenamiento y API


@pytest.fixture
def storage(tmp_path: Path) -> JSONStorage:
    """Almacenamiento vacío y exclusivo para cada prueba."""
    from nexora.infrastructure.persistence import JSONStorage

    storage = JSONStorage(tmp_path)
    storage.initialize()
    return storage


@pytest.fixture
def client(storage: JSONStorage) -> Iterator[TestClient]:
    """Cliente de la API que usa el almacenamiento de la prueba."""
    # Importación local: la aplicación debe cargarse después de fijar las variables.
    from fastapi.testclient import TestClient

    from nexora.infrastructure.persistence import get_storage
    from nexora.main import app

    app.dependency_overrides[get_storage] = lambda: storage

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# ---------------------------------------------------------------------- embeddings

_VOCABULARY = ("tenis", "futbol", "economia", "dolar")


class FakeEmbedder:
    """Embebedor predecible que no descarga modelos.

    Vector = cuántas veces aparece cada palabra del vocabulario, más una dimensión
    que distingue consultas de textos. Sin palabras en común, la similitud es 0;
    un titular con una sola palabra del vocabulario igual a la consulta da 0,5.
    """

    model_name = "fake"

    def embed_queries(self, texts: Sequence[str]) -> np.ndarray:
        return self._vectors(texts, marker=[1.0, 0.0])

    def embed_passages(self, texts: Sequence[str]) -> np.ndarray:
        return self._vectors(texts, marker=[0.0, 1.0])

    @staticmethod
    def _vectors(texts: Sequence[str], marker: list[float]) -> np.ndarray:
        from nexora.modules.matching.text import normalize_text

        rows = []
        for text in texts:
            words = normalize_text(text).split()
            rows.append([float(words.count(term)) for term in _VOCABULARY] + marker)
        return np.array(rows)


@pytest.fixture
def fake_embedder(client: TestClient) -> FakeEmbedder:
    """Reemplaza el modelo real en la API por FakeEmbedder."""
    from nexora.main import app
    from nexora.modules.matching.dependencies import get_embedder_provider

    fake = FakeEmbedder()
    app.dependency_overrides[get_embedder_provider] = lambda: lambda model_name: fake
    return fake


@pytest.fixture
def seed_articles(storage: JSONStorage) -> Callable[..., date]:
    """Guarda titulares en la edición en curso y devuelve esa edición."""
    from nexora.core.clock import utc_now
    from nexora.core.config import get_settings
    from nexora.core.editions import current_edition
    from nexora.modules.articles.models import Article
    from nexora.modules.articles.repository import ArticleRepository

    def seed(*titles: str) -> date:
        edition = current_edition(get_settings())
        now = utc_now()
        articles = [
            Article(
                edition=edition,
                url=f"https://medio.example.com/nota-{index}",
                title=title,
                published_at=now - timedelta(minutes=index),
                source_id="fuente",
                source_name="Medio",
                sections=["General"],
                collected_at=now,
            )
            for index, title in enumerate(titles)
        ]
        ArticleRepository(storage).replace_edition(edition, articles)
        return edition

    return seed
