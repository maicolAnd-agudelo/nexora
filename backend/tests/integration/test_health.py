"""Pruebas de integración del endpoint de salud."""

from datetime import datetime

from fastapi.testclient import TestClient

from nexora import __version__
from nexora.main import app


def test_health_returns_ok() -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "ok"
    assert body["version"] == __version__
    assert body["timezone"] == "America/Bogota"


def test_health_server_time_uses_configured_timezone() -> None:
    with TestClient(app) as client:
        body = client.get("/health").json()

    server_time = datetime.fromisoformat(body["server_time"])

    # America/Bogota es UTC-05:00 todo el año (Colombia no usa horario de verano).
    assert server_time.utcoffset() is not None
    assert server_time.utcoffset().total_seconds() == -5 * 3600
