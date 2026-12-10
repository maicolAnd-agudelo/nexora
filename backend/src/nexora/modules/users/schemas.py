"""Esquemas de entrada y salida de la API de usuarios."""

from datetime import datetime
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, EmailStr, field_validator, model_validator

from nexora.core.enums import SubscriptionMode, UserRole
from nexora.core.types import NonEmptyStr
from nexora.modules.users.models import KeywordList, Password, Subscription, Threshold


class _InputSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _not_null(value: Any) -> Any:
    if value is None:
        raise ValueError("Este campo no puede ser null.")
    return value


# ---------------------------------------------------------------------- usuarios


class UserCreate(_InputSchema):
    name: NonEmptyStr
    email: EmailStr
    role: UserRole
    password: Password | None = None
    subscription: Subscription | None = None

    @model_validator(mode="after")
    def check_role_rules(self) -> Self:
        if self.role == UserRole.ADMIN and self.password is None:
            raise ValueError("Los administradores requieren una contraseña.")
        if self.role == UserRole.SUBSCRIBER:
            if self.password is not None:
                raise ValueError("Los suscriptores no tienen contraseña.")
            if self.subscription is None:
                raise ValueError("Los suscriptores requieren una suscripción.")
        return self


class UserUpdate(_InputSchema):
    """Datos básicos. El rol se cambia con promote/demote y la contraseña con /password."""

    name: NonEmptyStr | None = None
    email: EmailStr | None = None

    @field_validator("name", "email")
    @classmethod
    def cannot_be_null(cls, value: Any) -> Any:
        return _not_null(value)


# ------------------------------------------------------------------- suscripción


class SubscriptionUpdate(_InputSchema):
    """Cambios parciales. La suscripción resultante se valida completa al guardar."""

    keywords: KeywordList | None = None
    exact_keywords: KeywordList | None = None
    threshold: Threshold | None = None
    mode: SubscriptionMode | None = None

    @field_validator("keywords", "exact_keywords", "threshold", "mode")
    @classmethod
    def cannot_be_null(cls, value: Any) -> Any:
        return _not_null(value)


# ------------------------------------------------------------ rol y contraseña


class PromoteRequest(_InputSchema):
    password: Password


class PasswordChange(_InputSchema):
    password: Password


# ---------------------------------------------------------------------- salida


class UserResponse(BaseModel):
    """Representación pública: nunca incluye el hash de la contraseña."""

    id: str
    name: str
    email: str
    role: UserRole
    enabled: bool
    subscription: Subscription | None
    created_at: datetime
    updated_at: datetime
