"""Pruebas de los bloqueos de tareas entre procesos."""

import time
from pathlib import Path

import pytest

from nexora.core.config import Settings, get_settings
from nexora.core.exceptions import ConflictError
from nexora.core.locks import TaskName, task_lock


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return get_settings().model_copy(update={"data_dir": tmp_path})


def test_lock_is_released_after_the_block(settings: Settings) -> None:
    with task_lock(settings, TaskName.COLLECTION, "ocupado"):
        pass
    with task_lock(settings, TaskName.COLLECTION, "ocupado"):
        pass


def test_same_task_conflicts(settings: Settings) -> None:
    with (
        task_lock(settings, TaskName.COLLECTION, "ocupado"),
        pytest.raises(ConflictError, match="ocupado"),
        task_lock(settings, TaskName.COLLECTION, "ocupado"),
    ):
        pass


def test_different_tasks_do_not_block_each_other(settings: Settings) -> None:
    with (
        task_lock(settings, TaskName.COLLECTION, "ocupado"),
        task_lock(settings, TaskName.MATCHING, "ocupado"),
    ):
        pass


def test_waits_before_giving_up(settings: Settings) -> None:
    with task_lock(settings, TaskName.COLLECTION, "ocupado"):
        start = time.monotonic()
        with (
            pytest.raises(ConflictError),
            task_lock(settings, TaskName.COLLECTION, "ocupado", wait_seconds=0.2),
        ):
            pass
        assert time.monotonic() - start >= 0.2
