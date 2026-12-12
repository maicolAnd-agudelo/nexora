"""Pruebas del bloqueo por intentos de inicio de sesión fallidos."""

from datetime import UTC, datetime, timedelta

from nexora.modules.auth.attempts import LoginAttempts

NOW = datetime(2026, 12, 12, 8, 0, tzinfo=UTC)
LOCKOUT = timedelta(minutes=15)
EMAIL = "jefa@example.com"


def make_attempts() -> LoginAttempts:
    return LoginAttempts(max_attempts=3, lockout=LOCKOUT)


def fail(attempts: LoginAttempts, times: int, at: datetime = NOW) -> None:
    for _ in range(times):
        attempts.register_failure(EMAIL, at)


def test_locks_after_max_failures() -> None:
    attempts = make_attempts()
    fail(attempts, 3)

    assert attempts.locked_for(EMAIL, NOW) == LOCKOUT
    assert attempts.locked_for("otra@example.com", NOW) is None


def test_not_locked_before_max_failures() -> None:
    attempts = make_attempts()
    fail(attempts, 2)

    assert attempts.locked_for(EMAIL, NOW) is None


def test_success_resets_the_counter() -> None:
    attempts = make_attempts()
    fail(attempts, 2)
    attempts.register_success(EMAIL)
    fail(attempts, 2)

    assert attempts.locked_for(EMAIL, NOW) is None


def test_lock_expires() -> None:
    attempts = make_attempts()
    fail(attempts, 3)

    assert attempts.locked_for(EMAIL, NOW + LOCKOUT) is None


def test_old_failures_are_forgotten() -> None:
    attempts = make_attempts()
    fail(attempts, 2)
    fail(attempts, 1, at=NOW + LOCKOUT + timedelta(minutes=1))

    assert attempts.locked_for(EMAIL, NOW + LOCKOUT + timedelta(minutes=1)) is None
