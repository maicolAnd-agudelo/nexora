"""Configuración del proveedor de IA y resúmenes por palabra clave."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from nexora.core.enums import KeywordType
from nexora.core.ids import new_id
from nexora.core.types import NonEmptyStr

AI_CONFIG_ID = "ai_config"
DEFAULT_MODEL = "qwen2.5:latest"


class AISettings(BaseModel):
    """Campos editables de la configuración de IA, con sus límites y valores por defecto.

    Los valores por defecto están pensados para un modelo de 7B en una GPU de 5 GB.
    """

    provider: Literal["ollama"] = "ollama"
    base_url: str | None = None  # Sin base_url la IA está "no configurada".
    model: NonEmptyStr = DEFAULT_MODEL
    timeout_seconds: int = Field(default=180, ge=10, le=1800)
    context_tokens: int = Field(default=4096, ge=1024, le=131072)
    candidates_per_keyword: int = Field(default=15, ge=1, le=50)
    articles_per_summary: int = Field(default=6, ge=1, le=20)
    max_chars_per_article: int = Field(default=1500, ge=200, le=20000)
    # Si la palabra clave aparece en la sección que asigna el medio (por ejemplo "fútbol" en
    # "Fútbol internacional"), el score no baja de este valor. 0 desactiva la regla.
    section_match_floor: int = Field(default=70, ge=0, le=100)

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        value = value.strip().rstrip("/")
        if not value.startswith(("http://", "https://")):
            raise ValueError("base_url debe empezar por http:// o https://.")
        return value


class AIConfig(AISettings):
    """Configuración global de la IA. Se guarda en DATA/ai_config.json (un solo registro)."""

    updated_at: datetime | None = None

    @property
    def configured(self) -> bool:
        return self.base_url is not None


class KeywordSummary(BaseModel):
    """Resumen de una palabra clave a partir de un conjunto de noticias.

    Se reutiliza entre usuarios con la misma palabra clave y las mismas noticias.
    """

    id: str = Field(default_factory=new_id)
    edition: date
    keyword_type: KeywordType
    keyword: str  # Normalizada: minúsculas y sin tildes.
    article_ids: list[str]  # Ordenados: identifican el conjunto de noticias.
    text: str
    model: str
    created_at: datetime
