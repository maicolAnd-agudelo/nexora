"""Pruebas de los tokens JWT."""

from datetime import timedelta

import pytest

from nexora.core.clock import utc_now
from nexora.core.exceptions import AuthenticationError
from nexora.core.tokens import create_access_token, decode_access_token

SECRET = "clave-de-pruebas-" + "x" * 48
HOUR = timedelta(hours=1)


def test_token_round_trip() -> None:
    token = create_access_token("usuario-1", 3, SECRET, utc_now(), HOUR)

    claims = decode_access_token(token, SECRET)

    assert (claims.user_id, claims.version) == ("usuario-1", 3)


def test_expired_token_is_rejected() -> None:
    token = create_access_token("usuario-1", 0, SECRET, utc_now() - 2 * HOUR, HOUR)

    with pytest.raises(AuthenticationError, match="expiró"):
        decode_access_token(token, SECRET)


def test_token_signed_with_another_key_is_rejected() -> None:
    token = create_access_token("usuario-1", 0, "otra-clave-" + "y" * 48, utc_now(), HOUR)

    with pytest.raises(AuthenticationError, match="inválido"):
        decode_access_token(token, SECRET)


def test_garbage_is_rejected() -> None:
    with pytest.raises(AuthenticationError, match="inválido"):
        decode_access_token("esto.no.es-un-token", SECRET)
