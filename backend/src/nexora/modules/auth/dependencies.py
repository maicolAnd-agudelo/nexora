"""Dependencias de FastAPI de la autenticación."""

from datetime import timedelta
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from nexora.core.config import Settings, get_settings
from nexora.core.exceptions import AuthenticationError
from nexora.infrastructure.persistence import BaseStorage, get_storage
from nexora.modules.auth.attempts import LoginAttempts
from nexora.modules.auth.service import AuthService
from nexora.modules.users.models import User
from nexora.modules.users.repository import UserRepository

# auto_error=False: el mensaje de "falta el token" lo da AuthenticationError, en español.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


@lru_cache
def get_login_attempts() -> LoginAttempts:
    """Un solo contador por proceso: debe sobrevivir entre peticiones."""
    settings = get_settings()
    return LoginAttempts(
        max_attempts=settings.login_max_attempts,
        lockout=timedelta(minutes=settings.login_lockout_minutes),
    )


def get_auth_service(
    storage: Annotated[BaseStorage, Depends(get_storage)],
    settings: Annotated[Settings, Depends(get_settings)],
    attempts: Annotated[LoginAttempts, Depends(get_login_attempts)],
) -> AuthService:
    return AuthService(users=UserRepository(storage), attempts=attempts, settings=settings)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


def require_admin(
    token: Annotated[str | None, Depends(oauth2_scheme)], service: AuthServiceDep
) -> User:
    """Exige un administrador activo con un token válido. Se aplica a toda la API."""
    if token is None:
        raise AuthenticationError("Inicia sesión para usar la API.")
    return service.authenticate(token)


CurrentAdmin = Annotated[User, Depends(require_admin)]
