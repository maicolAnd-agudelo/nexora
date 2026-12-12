"""Inicio de sesión, validación de tokens, cierre de sesión y cambio de contraseña."""

import math
from collections.abc import Callable
from datetime import datetime, timedelta

from nexora.core.clock import utc_now
from nexora.core.config import Settings
from nexora.core.exceptions import (
    AuthenticationError,
    NotFoundError,
    TooManyAttemptsError,
    ValidationFailedError,
)
from nexora.core.security import hash_password, verify_password
from nexora.core.tokens import create_access_token, decode_access_token
from nexora.infrastructure.secrets import jwt_secret
from nexora.modules.auth.attempts import LoginAttempts
from nexora.modules.auth.schemas import OwnPasswordChange, TokenResponse
from nexora.modules.users.models import User
from nexora.modules.users.repository import UserRepository

INVALID_CREDENTIALS = "Correo o contraseña incorrectos."
SESSION_REVOKED = "La sesión ya no es válida. Inicia sesión de nuevo."

# Si el correo no existe, la contraseña se verifica contra este hash: así la respuesta
# tarda lo mismo y no revela qué correos están registrados.
_DUMMY_HASH = hash_password("nexora-contraseña-de-relleno")


class AuthService:
    def __init__(
        self,
        users: UserRepository,
        attempts: LoginAttempts,
        settings: Settings,
        now: Callable[[], datetime] = utc_now,
    ) -> None:
        self._users = users
        self._attempts = attempts
        self._settings = settings
        self._now = now

    # --------------------------------------------------------------------- login

    def login(self, email: str, password: str) -> TokenResponse:
        key = email.strip().lower()
        now = self._now()

        remaining = self._attempts.locked_for(key, now)
        if remaining is not None:
            raise TooManyAttemptsError(math.ceil(remaining.total_seconds()))

        user = next((user for user in self._users.list_all() if user.email == key), None)
        password_hash = user.password_hash if user and user.password_hash else _DUMMY_HASH
        valid = verify_password(password, password_hash)

        if user is None or not user.is_active_admin or not valid:
            self._attempts.register_failure(key, now)
            raise AuthenticationError(INVALID_CREDENTIALS)

        self._attempts.register_success(key)
        return self._issue(user, now)

    # -------------------------------------------------------------------- tokens

    def authenticate(self, token: str) -> User:
        """El administrador dueño del token, si sigue activo y el token no fue revocado."""
        claims = decode_access_token(token, jwt_secret(self._settings))
        try:
            user = self._users.get(claims.user_id)
        except NotFoundError as exc:
            raise AuthenticationError(SESSION_REVOKED) from exc
        if not user.is_active_admin or user.token_version != claims.version:
            raise AuthenticationError(SESSION_REVOKED)
        return user

    # ------------------------------------------------------------------ sesiones

    def logout(self, user: User) -> None:
        """Cierra todas las sesiones del administrador."""
        self._save(user, token_version=user.token_version + 1)

    def change_own_password(self, user: User, data: OwnPasswordChange) -> TokenResponse:
        """Cambia la contraseña, cierra las demás sesiones y devuelve un token nuevo."""
        if not user.password_hash or not verify_password(data.current_password, user.password_hash):
            raise ValidationFailedError("La contraseña actual no es correcta.")
        updated = self._save(
            user,
            password_hash=hash_password(data.new_password),
            token_version=user.token_version + 1,
        )
        return self._issue(updated, self._now())

    # ------------------------------------------------------------------ privados

    def _issue(self, user: User, now: datetime) -> TokenResponse:
        lifetime = timedelta(minutes=self._settings.jwt_expire_minutes)
        token = create_access_token(
            user.id, user.token_version, jwt_secret(self._settings), now, lifetime
        )
        return TokenResponse(access_token=token, expires_in=int(lifetime.total_seconds()))

    def _save(self, user: User, **changes: object) -> User:
        updated = User.model_validate({**user.model_dump(), **changes, "updated_at": self._now()})
        return self._users.save(updated)
