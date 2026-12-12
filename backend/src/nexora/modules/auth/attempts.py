"""Bloqueo de un correo tras varios intentos de inicio de sesión fallidos.

Vive en memoria: la API corre como un solo proceso. Si se reinicia, los contadores
empiezan de cero, lo que es aceptable para frenar ataques de fuerza bruta.
"""

import threading
from dataclasses import dataclass
from datetime import datetime, timedelta

MAX_TRACKED = 10_000


@dataclass
class _Failures:
    count: int = 0
    first_at: datetime | None = None
    locked_until: datetime | None = None


class LoginAttempts:
    def __init__(self, max_attempts: int, lockout: timedelta) -> None:
        self._max_attempts = max_attempts
        self._lockout = lockout
        self._records: dict[str, _Failures] = {}
        self._lock = threading.Lock()

    def locked_for(self, key: str, now: datetime) -> timedelta | None:
        """Tiempo de bloqueo que le queda a `key`, o None si puede intentar."""
        with self._lock:
            record = self._records.get(key)
            if record is None or record.locked_until is None:
                return None
            if now >= record.locked_until:
                del self._records[key]
                return None
            return record.locked_until - now

    def register_failure(self, key: str, now: datetime) -> None:
        with self._lock:
            if len(self._records) >= MAX_TRACKED:
                self._forget_expired(now)
            record = self._records.setdefault(key, _Failures())
            # Los fallos más antiguos que la ventana de bloqueo se olvidan.
            if record.first_at is None or now - record.first_at > self._lockout:
                record.count, record.first_at = 0, now
            record.count += 1
            if record.count >= self._max_attempts:
                record.locked_until = now + self._lockout
                record.count, record.first_at = 0, None

    def register_success(self, key: str) -> None:
        with self._lock:
            self._records.pop(key, None)

    def _forget_expired(self, now: datetime) -> None:
        for key, record in list(self._records.items()):
            locked = record.locked_until is not None and now < record.locked_until
            recent = record.first_at is not None and now - record.first_at <= self._lockout
            if not locked and not recent:
                del self._records[key]
