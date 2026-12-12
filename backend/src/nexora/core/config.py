"""Configuración central de Nexora, leída desde variables de entorno y `.env`."""

from functools import lru_cache
from pathlib import Path
from typing import Any, Literal, Self
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from apscheduler.triggers.cron import CronTrigger
from pydantic import EmailStr, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/  ←  src/  ←  nexora/  ←  core/  ←  config.py
BACKEND_DIR = Path(__file__).resolve().parents[3]

DEFAULT_EMBEDDINGS_MODEL = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
MIN_JWT_SECRET_LENGTH = 32


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
    )

    app_name: str = "Nexora"
    app_env: Literal["development", "production", "test"] = "development"
    app_host: str = "127.0.0.1"
    app_port: int = Field(default=8000, ge=1, le=65535)
    app_timezone: str = "America/Bogota"

    data_dir: Path = Path("DATA")

    processing_hour: int = Field(default=19, ge=0, le=23)
    scraping_runs_retention_days: int = Field(default=7, ge=1)

    scraping_timeout_seconds: float = Field(default=15.0, gt=0)
    scraping_max_concurrency: int = Field(default=5, ge=1, le=50)
    scraping_user_agent: str = "NexoraBot/0.1"

    embeddings_model: str = DEFAULT_EMBEDDINGS_MODEL
    embeddings_cache_dir: Path = Path(".cache/models")

    initial_admin_name: str = "Admin"
    initial_admin_email: str | None = None
    initial_admin_password: SecretStr | None = None

    jwt_secret_key: SecretStr | None = None
    jwt_expire_minutes: int = Field(default=60, ge=5, le=1440)
    login_max_attempts: int = Field(default=5, ge=1, le=100)
    login_lockout_minutes: int = Field(default=15, ge=1, le=1440)

    smtp_host: str | None = None
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_security: Literal["none", "starttls", "ssl"] = "starttls"
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_timeout_seconds: float = Field(default=15.0, gt=0)
    email_from_address: EmailStr | None = None
    email_from_name: str = "Nexora"
    email_max_items_per_keyword: int = Field(default=10, ge=1, le=50)

    collection_cron: str = "0 1,7,13 * * *"
    delivery_retry_interval_minutes: int = Field(default=30, ge=1, le=1440)
    delivery_max_retries: int = Field(default=3, ge=0, le=20)
    processing_runs_retention_days: int = Field(default=30, ge=1)
    deliveries_retention_days: int = Field(default=30, ge=1)

    @field_validator("app_timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError(f"Zona horaria no válida: {value!r}") from exc
        return value

    @field_validator("collection_cron")
    @classmethod
    def validate_cron(cls, value: str) -> str:
        try:
            CronTrigger.from_crontab(value, timezone="UTC")
        except ValueError as exc:
            raise ValueError(f"Expresión cron no válida: {value!r} ({exc})") from exc
        return value

    @field_validator("data_dir", "embeddings_cache_dir")
    @classmethod
    def resolve_relative_path(cls, value: Path) -> Path:
        # Una ruta relativa se interpreta siempre desde backend/,
        # sin importar el directorio desde el que se ejecute la aplicación.
        return value if value.is_absolute() else BACKEND_DIR / value

    @field_validator(
        "initial_admin_email",
        "initial_admin_password",
        "jwt_secret_key",
        "smtp_host",
        "smtp_username",
        "email_from_address",
        mode="before",
    )
    @classmethod
    def blank_as_none(cls, value: Any) -> Any:
        # Una variable vacía en el .env equivale a no configurarla.
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and len(value.get_secret_value()) < MIN_JWT_SECRET_LENGTH:
            raise ValueError(
                f"JWT_SECRET_KEY debe tener al menos {MIN_JWT_SECRET_LENGTH} caracteres "
                "(genera una con: openssl rand -hex 32), o déjala vacía para generarla."
            )
        return value

    @field_validator("smtp_password", mode="before")
    @classmethod
    def clean_smtp_password(cls, value: Any) -> Any:
        # Gmail muestra la contraseña de aplicación en grupos de 4: se quitan los espacios.
        if isinstance(value, SecretStr):
            value = value.get_secret_value()
        if isinstance(value, str):
            return "".join(value.split()) or None
        return value

    @model_validator(mode="after")
    def check_smtp_credentials(self) -> Self:
        if (self.smtp_username is None) != (self.smtp_password is None):
            raise ValueError("Define SMTP_USERNAME y SMTP_PASSWORD juntos, o ninguno de los dos.")
        return self

    @property
    def timezone(self) -> ZoneInfo:
        return ZoneInfo(self.app_timezone)

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @property
    def initial_admin_configured(self) -> bool:
        return self.initial_admin_email is not None and self.initial_admin_password is not None

    @property
    def smtp_configured(self) -> bool:
        return self.smtp_host is not None and self.email_from_address is not None


@lru_cache
def get_settings() -> Settings:
    return Settings()
