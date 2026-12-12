"""Tokens de acceso JWT firmados con HS256."""

from dataclasses import dataclass
from datetime import datetime, timedelta

import jwt

from nexora.core.exceptions import AuthenticationError

ALGORITHM = "HS256"
ISSUER = "nexora"
REQUIRED_CLAIMS = ["sub", "ver", "iat", "exp", "iss"]


@dataclass(frozen=True, slots=True)
class TokenClaims:
    user_id: str
    version: int  # Versión de credenciales del usuario cuando se emitió el token.


def create_access_token(
    user_id: str, version: int, secret: str, now: datetime, lifetime: timedelta
) -> str:
    payload = {
        "sub": user_id,
        "ver": version,
        "iat": now,
        "exp": now + lifetime,
        "iss": ISSUER,
    }
    return jwt.encode(payload, secret, algorithm=ALGORITHM)


def decode_access_token(token: str, secret: str) -> TokenClaims:
    """Valida firma, emisor y expiración. Lanza AuthenticationError si algo falla."""
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[ALGORITHM],  # Lista fija: nunca se acepta el algoritmo del token.
            issuer=ISSUER,
            options={"require": REQUIRED_CLAIMS},
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("La sesión expiró. Inicia sesión de nuevo.") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthenticationError("Token inválido.") from exc

    user_id, version = payload["sub"], payload["ver"]
    if not isinstance(user_id, str) or not isinstance(version, int):
        raise AuthenticationError("Token inválido.")
    return TokenClaims(user_id=user_id, version=version)
