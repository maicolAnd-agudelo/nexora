"""Configuración central de Nexora, leída desde variables de entorno y `.env`."""

from functools import lru_cache
from pathlib import Path
from typing import Any, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/  ←  src/  ←  nexora/  ←  core/  ←  config.py
BACKEND_DIR = Path(__file__).resolve().parents[3]

DEFAULT_EMBEDDINGS_MODEL = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"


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

    @field_validator("app_timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError(f"Zona horaria no válida: {value!r}") from exc
        return value

    @field_validator("data_dir", "embeddings_cache_dir")
    @classmethod
    def resolve_relative_path(cls, value: Path) -> Path:
        # Una ruta relativa se interpreta siempre desde backend/,
        # sin importar el directorio desde el que se ejecute la aplicación.
        return value if value.is_absolute() else BACKEND_DIR / value

    @field_validator("initial_admin_email", "initial_admin_password", mode="before")
    @classmethod
    def blank_as_none(cls, value: Any) -> Any:
        # Una variable vacía en el .env equivale a no configurarla.
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @property
    def timezone(self) -> ZoneInfo:
        return ZoneInfo(self.app_timezone)

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @property
    def initial_admin_configured(self) -> bool:
        return self.initial_admin_email is not None and self.initial_admin_password is not None


@lru_cache
def get_settings() -> Settings:
    return Settings()
