"""Creación del administrador inicial al arrancar la aplicación."""

import logging

from nexora.core.config import Settings
from nexora.core.enums import UserRole
from nexora.infrastructure.persistence import BaseStorage
from nexora.modules.users.models import User
from nexora.modules.users.repository import UserRepository
from nexora.modules.users.schemas import UserCreate
from nexora.modules.users.service import UserService

logger = logging.getLogger(__name__)


def bootstrap_initial_admin(storage: BaseStorage, settings: Settings) -> User | None:
    """Crea el primer administrador si no existe ninguno y está configurado en el .env.

    Si la configuración es inválida (por ejemplo, una contraseña corta), lanza el error
    de validación: la aplicación no arranca con un administrador débil.
    """
    service = UserService(UserRepository(storage))

    if service.has_admin():
        return None

    if not settings.initial_admin_configured:
        logger.warning(
            "No hay administradores. Define INITIAL_ADMIN_EMAIL e INITIAL_ADMIN_PASSWORD "
            "en el .env y reinicia para crear el primero."
        )
        return None

    admin = service.create_user(
        UserCreate(
            name=settings.initial_admin_name,
            email=settings.initial_admin_email,
            role=UserRole.ADMIN,
            password=settings.initial_admin_password.get_secret_value(),
        )
    )
    logger.warning(
        "Administrador inicial creado (%s). Borra INITIAL_ADMIN_PASSWORD del .env.", admin.email
    )
    return admin
