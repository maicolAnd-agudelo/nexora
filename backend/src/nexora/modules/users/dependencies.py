"""Dependencias de FastAPI del módulo de usuarios."""

from typing import Annotated

from fastapi import Depends

from nexora.infrastructure.persistence import BaseStorage, get_storage
from nexora.modules.users.repository import UserRepository
from nexora.modules.users.service import UserService


def get_user_service(storage: Annotated[BaseStorage, Depends(get_storage)]) -> UserService:
    return UserService(UserRepository(storage))


UserServiceDep = Annotated[UserService, Depends(get_user_service)]
