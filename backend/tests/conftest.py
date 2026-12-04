"""Configuración global de las pruebas.

pytest carga este archivo antes que los módulos de prueba, así que estas variables
quedan fijadas antes de importar la aplicación. Las variables de entorno tienen
prioridad sobre el .env: las pruebas no dependen de la configuración local ni
escriben en el DATA/ real.
"""

import os
import shutil
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

_TEST_DATA_DIR = tempfile.mkdtemp(prefix="nexora-tests-")

os.environ["APP_ENV"] = "test"
os.environ["APP_TIMEZONE"] = "America/Bogota"
os.environ["DATA_DIR"] = _TEST_DATA_DIR


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    shutil.rmtree(_TEST_DATA_DIR, ignore_errors=True)


@pytest.fixture
def client(tmp_path: Path) -> Iterator["TestClient"]:  # noqa: F821
    """Cliente de la API con un almacenamiento vacío y exclusivo para cada prueba."""
    # Importación local: la aplicación debe cargarse después de fijar las variables.
    from fastapi.testclient import TestClient

    from nexora.infrastructure.persistence import JSONStorage, get_storage
    from nexora.main import app

    storage = JSONStorage(tmp_path)
    storage.initialize()
    app.dependency_overrides[get_storage] = lambda: storage

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()