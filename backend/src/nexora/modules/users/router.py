"""Endpoints de usuarios, suscripciones, roles y contraseñas."""

from fastapi import APIRouter, status

from nexora.core.enums import UserRole
from nexora.modules.users.dependencies import UserServiceDep
from nexora.modules.users.models import Subscription, User
from nexora.modules.users.schemas import (
    PasswordChange,
    PromoteRequest,
    SubscriptionUpdate,
    UserCreate,
    UserResponse,
    UserUpdate,
)

router = APIRouter(prefix="/users", tags=["users"])


# ---------------------------------------------------------------------- usuarios


@router.get("", response_model=list[UserResponse], summary="Listar usuarios")
def list_users(service: UserServiceDep, role: UserRole | None = None) -> list[User]:
    return service.list_users(role)


@router.get("/{user_id}", response_model=UserResponse, summary="Obtener un usuario")
def get_user(user_id: str, service: UserServiceDep) -> User:
    return service.get_user(user_id)


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear un administrador o un suscriptor",
)
def create_user(data: UserCreate, service: UserServiceDep) -> User:
    return service.create_user(data)


@router.patch("/{user_id}", response_model=UserResponse, summary="Editar nombre o correo")
def update_user(user_id: str, data: UserUpdate, service: UserServiceDep) -> User:
    return service.update_user(user_id, data)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Eliminar")
def delete_user(user_id: str, service: UserServiceDep) -> None:
    service.delete_user(user_id)


@router.post("/{user_id}/enable", response_model=UserResponse, summary="Activar")
def enable_user(user_id: str, service: UserServiceDep) -> User:
    return service.set_enabled(user_id, enabled=True)


@router.post("/{user_id}/disable", response_model=UserResponse, summary="Pausar")
def disable_user(user_id: str, service: UserServiceDep) -> User:
    return service.set_enabled(user_id, enabled=False)


# ------------------------------------------------------------------- suscripción


@router.put(
    "/{user_id}/subscription",
    response_model=UserResponse,
    summary="Crear o reemplazar la suscripción",
)
def set_subscription(user_id: str, data: Subscription, service: UserServiceDep) -> User:
    return service.set_subscription(user_id, data)


@router.patch(
    "/{user_id}/subscription",
    response_model=UserResponse,
    summary="Modificar campos de la suscripción",
)
def update_subscription(user_id: str, data: SubscriptionUpdate, service: UserServiceDep) -> User:
    return service.update_subscription(user_id, data)


@router.delete(
    "/{user_id}/subscription",
    response_model=UserResponse,
    summary="Quitar la suscripción (solo administradores)",
)
def remove_subscription(user_id: str, service: UserServiceDep) -> User:
    return service.remove_subscription(user_id)


# ------------------------------------------------------------ rol y contraseña


@router.post(
    "/{user_id}/promote",
    response_model=UserResponse,
    summary="Convertir un suscriptor en administrador",
)
def promote_user(user_id: str, data: PromoteRequest, service: UserServiceDep) -> User:
    return service.promote(user_id, data)


@router.post(
    "/{user_id}/demote",
    response_model=UserResponse,
    summary="Convertir un administrador en suscriptor",
)
def demote_user(user_id: str, service: UserServiceDep) -> User:
    return service.demote(user_id)


@router.post(
    "/{user_id}/password",
    response_model=UserResponse,
    summary="Cambiar la contraseña de un administrador",
)
def change_password(user_id: str, data: PasswordChange, service: UserServiceDep) -> User:
    return service.change_password(user_id, data)
