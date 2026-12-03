"""Configuración global de las pruebas.

pytest carga este archivo antes que los módulos de prueba, así que estas variables
quedan fijadas antes de importar la aplicación. Las variables de entorno tienen
prioridad sobre el .env: las pruebas no dependen de la configuración local ni
escriben en el DATA/ real.
"""

import os
import shutil
import tempfile

import pytest

_TEST_DATA_DIR = tempfile.mkdtemp(prefix="nexora-tests-")

os.environ["APP_ENV"] = "test"
os.environ["APP_TIMEZONE"] = "America/Bogota"
os.environ["DATA_DIR"] = _TEST_DATA_DIR


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    shutil.rmtree(_TEST_DATA_DIR, ignore_errors=True)