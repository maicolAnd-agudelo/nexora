"""Hora actual de la aplicación. Las fechas se almacenan siempre en UTC."""

from datetime import UTC, datetime


def utc_now() -> datetime:
    return datetime.now(UTC)
