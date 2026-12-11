"""Pruebas de los horarios del worker, sin esperar a que se cumplan."""

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from pydantic import ValidationError

from nexora.core.config import Settings, get_settings
from nexora.modules.processing.schedule import (
    collection_trigger,
    next_fire_times,
    processing_trigger,
)
from nexora.workers import jobs
from nexora.workers.scheduler import build_scheduler

BOGOTA = ZoneInfo("America/Bogota")


def make_settings(**changes: Any) -> Settings:
    defaults = {
        "app_timezone": "America/Bogota",
        "collection_cron": "0 1,7,13 * * *",
        "processing_hour": 19,
    }
    return get_settings().model_copy(update={**defaults, **changes})


def test_next_collections_follow_the_cron() -> None:
    now = datetime(2026, 12, 11, 8, 0, tzinfo=BOGOTA)

    times = next_fire_times(collection_trigger(make_settings()), now, 3)

    assert [(time.day, time.hour) for time in times] == [(11, 13), (12, 1), (12, 7)]


def test_processing_runs_at_processing_hour() -> None:
    now = datetime(2026, 12, 11, 19, 30, tzinfo=BOGOTA)

    [time] = next_fire_times(processing_trigger(make_settings()), now, 1)

    assert (time.day, time.hour, time.minute) == (12, 19, 0)


def test_scheduler_registers_the_three_jobs() -> None:
    scheduler = build_scheduler(make_settings())

    registered = {job.id: job.func for job in scheduler.get_jobs()}

    assert registered == {"collect": jobs.collect, "process": jobs.process, "retry": jobs.retry}


def test_invalid_cron_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, collection_cron="cada hora")
