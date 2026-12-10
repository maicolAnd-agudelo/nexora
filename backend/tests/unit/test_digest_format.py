"""Pruebas del formato del contenido del correo."""

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from nexora.modules.deliveries.digest import edition_label, safe_url, shorten, time_label

BOGOTA = ZoneInfo("America/Bogota")


def test_edition_label_in_spanish() -> None:
    assert edition_label(date(2026, 12, 10)) == "10 de diciembre de 2026"


def test_time_label_uses_local_time() -> None:
    moment = datetime(2026, 12, 10, 20, 15, tzinfo=UTC)  # 3:15 p. m. en Bogotá.
    assert time_label(moment, BOGOTA) == "10 dic · 3:15 p. m."


def test_time_label_morning_and_midnight() -> None:
    assert time_label(datetime(2026, 12, 10, 14, 5, tzinfo=UTC), BOGOTA).endswith("9:05 a. m.")
    assert time_label(datetime(2026, 12, 10, 5, 0, tzinfo=UTC), BOGOTA).endswith("12:00 a. m.")


def test_shorten_cuts_at_word_boundary() -> None:
    text = "uno dos tres cuatro cinco"

    assert shorten(text, limit=100) == text
    assert shorten(text, limit=12) == "uno dos tres…"
    assert shorten(text, limit=10) == "uno dos…"


def test_safe_url_only_allows_http() -> None:
    assert safe_url("https://www.eltiempo.com/nota") == "https://www.eltiempo.com/nota"
    assert safe_url("javascript:alert(1)") is None
