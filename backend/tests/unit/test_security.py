"""Pruebas del hash de contraseñas."""

from nexora.core.security import hash_password, verify_password


def test_hash_is_argon2_and_not_the_password() -> None:
    password_hash = hash_password("contraseña-segura-123")

    assert password_hash.startswith("$argon2id$")
    assert "contraseña-segura-123" not in password_hash


def test_verify_accepts_correct_and_rejects_wrong_password() -> None:
    password_hash = hash_password("contraseña-segura-123")

    assert verify_password("contraseña-segura-123", password_hash) is True
    assert verify_password("otra-contraseña", password_hash) is False


def test_verify_rejects_invalid_hash() -> None:
    assert verify_password("contraseña-segura-123", "no-es-un-hash") is False
