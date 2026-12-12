"""Esquemas de la API de autenticación."""

from pydantic import BaseModel, ConfigDict, Field

from nexora.modules.users.models import MAX_PASSWORD_LENGTH, Password


class TokenResponse(BaseModel):
    """Formato estándar de OAuth2: lo entiende el botón Authorize de Swagger."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int  # Segundos hasta que expira.


class OwnPasswordChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=1, max_length=MAX_PASSWORD_LENGTH)
    new_password: Password
