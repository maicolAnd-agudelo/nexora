"""Pruebas de la ventana y las ediciones diarias."""

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from nexora.core.editions import edition_for, window_for

BOGOTA = ZoneInfo("America/Bogota")
HOUR = 19


def bogota(
    year: int, month: int, day: int, hour: int, minute: int = 0, second: int = 0
) -> datetime:
    return datetime(year, month, day, hour, minute, second, tzinfo=BOGOTA)


def test_before_cutoff_belongs_to_same_day() -> None:
    assert edition_for(bogota(2026, 12, 4, 18, 59, 59), BOGOTA, HOUR) == date(2026, 12, 4)


def test_at_cutoff_belongs_to_next_day() -> None:
    assert edition_for(bogota(2026, 12, 4, 19), BOGOTA, HOUR) == date(2026, 12, 5)


def test_after_midnight_belongs_to_same_day() -> None:
    assert edition_for(bogota(2026, 12, 5, 0, 30), BOGOTA, HOUR) == date(2026, 12, 5)


def test_utc_moments_are_converted_to_local_time() -> None:
    # 23:59 UTC = 18:59 en Bogotá; 00:00 UTC = 19:00 en Bogotá.
    assert edition_for(datetime(2026, 12, 4, 23, 59, tzinfo=UTC), BOGOTA, HOUR) == date(2026, 12, 4)
    assert edition_for(datetime(2026, 12, 5, 0, 0, tzinfo=UTC), BOGOTA, HOUR) == date(2026, 12, 5)


def test_window_goes_from_previous_cutoff_to_edition_cutoff() -> None:
    window = window_for(date(2026, 12, 4), BOGOTA, HOUR)

    assert window.start == bogota(2026, 12, 3, 19)
    assert window.end == bogota(2026, 12, 4, 19)


def test_window_includes_start_and_excludes_end() -> None:
    window = window_for(date(2026, 12, 4), BOGOTA, HOUR)

    assert window.contains(window.start)
    assert window.contains(window.end - timedelta(microseconds=1))
    assert not window.contains(window.end)


def test_window_and_edition_are_consistent() -> None:
    edition = date(2026, 12, 4)
    window = window_for(edition, BOGOTA, HOUR)

    assert edition_for(window.start, BOGOTA, HOUR) == edition
    assert edition_for(window.end - timedelta(seconds=1), BOGOTA, HOUR) == edition
    assert edition_for(window.end, BOGOTA, HOUR) == edition + timedelta(days=1)


def test_naive_datetime_is_rejected() -> None:
    with pytest.raises(ValueError):
        edition_for(datetime(2026, 12, 4, 12, 0), BOGOTA, HOUR)
