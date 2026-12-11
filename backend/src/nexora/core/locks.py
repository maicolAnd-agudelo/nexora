"""Bloqueos de tareas entre procesos: API, worker y cron comparten DATA_DIR.

Un bloqueo en archivo garantiza que la misma tarea no se ejecute dos veces a la vez,
venga de donde venga. Si un proceso muere, el sistema operativo libera su bloqueo.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from enum import StrEnum

from filelock import FileLock, Timeout

from nexora.core.config import Settings
from nexora.core.exceptions import ConflictError


class TaskName(StrEnum):
    COLLECTION = "collection"
    MATCHING = "matching"
    DELIVERY = "delivery"
    PROCESSING = "processing"


@contextmanager
def task_lock(
    settings: Settings, task: TaskName, message: str, wait_seconds: float = 0
) -> Iterator[None]:
    """Ejecuta el bloque solo si nadie más ejecuta la tarea; si no, lanza ConflictError.

    Con wait_seconds > 0 espera ese tiempo a que la tarea termine antes de rendirse.
    """
    directory = settings.data_dir / ".locks" / "tasks"
    directory.mkdir(parents=True, exist_ok=True)
    lock = FileLock(directory / f"{task}.lock")
    try:
        lock.acquire(timeout=wait_seconds)
    except Timeout as exc:
        raise ConflictError(message) from exc
    try:
        yield
    finally:
        lock.release()
