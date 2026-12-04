"""Entidad User tal como se almacena."""

from datetime import datetime
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from nexora.core.enums import SubscriptionMode, UserRole
from nexora.core.ids import new_id
from nexora.core.types import NonEmptyStr

MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128
MAX_KEYWORDS = 50


def _remove_duplicate_keywords(keywords: list[str]) -> list[str]:
    """Quita repetidas sin distinguir mayúsculas, conservando la primera aparición."""
    seen: set[str] = set()
    unique: list[str] = []
    for keyword in keywords:
        key = keyword.casefold()
        if key not in seen:
            seen.add(key)
            unique.append(keyword)
    return unique


Keyword = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
KeywordList = Annotated[
    list[Keyword],
    Field(min_length=1, max_length=MAX_KEYWORDS),
    AfterValidator(_remove_duplicate_keywords),
]
Threshold = Annotated[int, Field(ge=1, le=100)]
Password = Annotated[
    str, StringConstraints(min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH)
]


class Subscription(BaseModel):
    """Qué noticias recibe un usuario y cómo se seleccionan."""

    model_config = ConfigDict(extra="forbid")

    keywords: KeywordList
    threshold: Threshold
    mode: SubscriptionMode


class User(BaseModel):
    id: str = Field(default_factory=new_id)
    name: NonEmptyStr
    email: EmailStr
    role: UserRole
    password_hash: str | None = None
    enabled: bool = True
    subscription: Subscription | None = None
    created_at: datetime
    updated_at: datetime

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.lower()

    @model_validator(mode="after")
    def check_role_rules(self) -> Self:
        if self.role == UserRole.ADMIN and not self.password_hash:
            raise ValueError("Los administradores requieren una contraseña.")
        if self.role == UserRole.SUBSCRIBER:
            if self.password_hash is not None:
                raise ValueError("Los suscriptores no tienen contraseña.")
            if self.subscription is None:
                raise ValueError("Los suscriptores requieren una suscripción.")
        return self

    @property
    def is_active_admin(self) -> bool:
        return self.role == UserRole.ADMIN and self.enabled
