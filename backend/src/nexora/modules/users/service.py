"""Reglas de negocio de los usuarios."""

from typing import Any

from pydantic import ValidationError

from nexora.core.clock import utc_now
from nexora.core.enums import UserRole
from nexora.core.exceptions import ConflictError, NotFoundError, ValidationFailedError
from nexora.core.security import hash_password
from nexora.modules.users.models import Subscription, User
from nexora.modules.users.repository import UserRepository
from nexora.modules.users.schemas import (
    PasswordChange,
    PromoteRequest,
    SubscriptionUpdate,
    UserCreate,
    UserUpdate,
)


class UserService:
    def __init__(self, repository: UserRepository) -> None:
        self._repository = repository

    # ------------------------------------------------------------------ consultas

    def list_users(self, role: UserRole | None = None) -> list[User]:
        users = self._repository.list_all()
        if role is not None:
            users = [user for user in users if user.role == role]
        return sorted(users, key=lambda user: user.created_at)

    def get_user(self, user_id: str) -> User:
        return self._repository.get(user_id)

    def has_admin(self) -> bool:
        return any(user.role == UserRole.ADMIN for user in self._repository.list_all())

    # ------------------------------------------------------------------- usuarios

    def create_user(self, data: UserCreate) -> User:
        email = data.email.lower()
        self._ensure_email_available(email)

        now = utc_now()
        user = self._validate(
            {
                "name": data.name,
                "email": email,
                "role": data.role,
                "password_hash": hash_password(data.password) if data.password else None,
                "subscription": data.subscription,
                "created_at": now,
                "updated_at": now,
            }
        )
        return self._repository.add(user)

    def update_user(self, user_id: str, data: UserUpdate) -> User:
        user = self.get_user(user_id)
        changes = data.model_dump(exclude_unset=True)

        if "email" in changes:
            changes["email"] = changes["email"].lower()
            self._ensure_email_available(changes["email"], exclude_user_id=user_id)

        return self._save(user, changes)

    def delete_user(self, user_id: str) -> None:
        # Un administrador eliminado pierde sus sesiones: su token ya no encuentra al usuario.
        user = self.get_user(user_id)
        self._ensure_not_last_active_admin(user, "eliminar")
        self._repository.delete(user_id)

    def set_enabled(self, user_id: str, enabled: bool) -> User:
        # Un administrador pausado pierde sus sesiones: solo los activos pasan la autenticación.
        user = self.get_user(user_id)
        if not enabled:
            self._ensure_not_last_active_admin(user, "pausar")
        return self._save(user, {"enabled": enabled})

    # ---------------------------------------------------------------- suscripción

    def set_subscription(self, user_id: str, subscription: Subscription) -> User:
        return self._save(self.get_user(user_id), {"subscription": subscription})

    def update_subscription(self, user_id: str, data: SubscriptionUpdate) -> User:
        user = self.get_user(user_id)
        if user.subscription is None:
            raise NotFoundError(
                "El usuario no tiene suscripción. Usa PUT /users/{id}/subscription para crearla."
            )
        merged = {**user.subscription.model_dump(), **data.model_dump(exclude_unset=True)}
        return self._save(user, {"subscription": merged})

    def remove_subscription(self, user_id: str) -> User:
        user = self.get_user(user_id)
        if user.role == UserRole.SUBSCRIBER:
            raise ValidationFailedError(
                "Un suscriptor debe tener una suscripción. Pausa o elimina el usuario si ya no "
                "debe recibir correos."
            )
        return self._save(user, {"subscription": None})

    # ---------------------------------------------------------- rol y contraseña

    def promote(self, user_id: str, data: PromoteRequest) -> User:
        user = self.get_user(user_id)
        if user.role == UserRole.ADMIN:
            raise ConflictError("El usuario ya es administrador.")
        return self._save(
            user,
            {
                "role": UserRole.ADMIN,
                "password_hash": hash_password(data.password),
                "token_version": user.token_version + 1,
            },
        )

    def demote(self, user_id: str) -> User:
        # Al dejar de ser administrador, sus tokens dejan de pasar la autenticación.
        user = self.get_user(user_id)
        if user.role == UserRole.SUBSCRIBER:
            raise ConflictError("El usuario ya es suscriptor.")
        self._ensure_not_last_active_admin(user, "convertir en suscriptor")
        if user.subscription is None:
            raise ValidationFailedError(
                "Asigna una suscripción al usuario antes de convertirlo en suscriptor."
            )
        return self._save(user, {"role": UserRole.SUBSCRIBER, "password_hash": None})

    def change_password(self, user_id: str, data: PasswordChange) -> User:
        """Cambia la contraseña de un administrador y cierra todas sus sesiones."""
        user = self.get_user(user_id)
        if user.role != UserRole.ADMIN:
            raise ValidationFailedError("Solo los administradores tienen contraseña.")
        return self._save(
            user,
            {
                "password_hash": hash_password(data.password),
                "token_version": user.token_version + 1,
            },
        )

    # ------------------------------------------------------------------- privados

    def _ensure_email_available(self, email: str, exclude_user_id: str | None = None) -> None:
        for user in self._repository.list_all():
            if user.id != exclude_user_id and user.email == email:
                raise ConflictError(f"Ya existe un usuario con el correo {email}.")

    def _ensure_not_last_active_admin(self, user: User, action: str) -> None:
        if not user.is_active_admin:
            return
        others = [
            other
            for other in self._repository.list_all()
            if other.id != user.id and other.is_active_admin
        ]
        if not others:
            raise ConflictError(f"No se puede {action} al último administrador activo.")

    @staticmethod
    def _validate(payload: dict[str, Any]) -> User:
        try:
            return User.model_validate(payload)
        except ValidationError as exc:
            raise ValidationFailedError("; ".join(error["msg"] for error in exc.errors())) from exc

    def _save(self, user: User, changes: dict[str, Any]) -> User:
        # Se valida la entidad completa: un cambio no puede dejarla en un estado inválido.
        updated = self._validate({**user.model_dump(), **changes, "updated_at": utc_now()})
        return self._repository.save(updated)
