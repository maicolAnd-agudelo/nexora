"""Endpoints de autenticación de administradores."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from nexora.modules.auth.dependencies import AuthServiceDep, CurrentAdmin
from nexora.modules.auth.schemas import OwnPasswordChange, TokenResponse
from nexora.modules.users.models import User
from nexora.modules.users.schemas import UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse, summary="Iniciar sesión")
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], service: AuthServiceDep
) -> TokenResponse:
    """Formulario estándar de OAuth2: en `username` va el correo del administrador."""
    return service.login(form.username, form.password)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Cerrar sesión")
def logout(admin: CurrentAdmin, service: AuthServiceDep) -> None:
    """Cierra todas las sesiones del administrador: sus tokens dejan de servir."""
    service.logout(admin)


@router.get("/me", response_model=UserResponse, summary="Administrador de la sesión")
def me(admin: CurrentAdmin) -> User:
    return admin


@router.post("/me/password", response_model=TokenResponse, summary="Cambiar mi contraseña")
def change_own_password(
    data: OwnPasswordChange, admin: CurrentAdmin, service: AuthServiceDep
) -> TokenResponse:
    """Pide la contraseña actual. Cierra las demás sesiones y devuelve un token nuevo."""
    return service.change_own_password(admin, data)
