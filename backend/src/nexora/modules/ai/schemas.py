"""Esquemas de la API de IA."""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from nexora.core.types import NonEmptyStr
from nexora.modules.ai.models import AISettings
from nexora.modules.contents.models import ContentMethod

# ------------------------------------------------------------------ configuración


class AIConfigUpdate(AISettings):
    """Configuración completa (PUT): los campos que falten toman su valor por defecto."""

    model_config = ConfigDict(extra="forbid")


class AIStatus(BaseModel):
    configured: bool
    provider: str
    base_url: str | None
    model: str
    reachable: bool
    model_available: bool
    available_models: list[str]
    error: str | None


# ------------------------------------------------------------------------ prueba


class AITestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    keyword: NonEmptyStr = Field(max_length=100)
    edition: date | None = None
    model: str | None = None  # Para comparar modelos sin cambiar la configuración.
    summarize: bool = True
    threshold: int = Field(default=60, ge=1, le=100)  # Score mínimo para entrar al resumen.


class AITestCandidate(BaseModel):
    article_id: str
    title: str
    source_name: str
    url: str
    semantic_score: float
    literal_match: bool
    section_match: bool  # Si es True, el score no baja de section_match_floor.
    ai_score: int | None  # None: el modelo no lo puntuó ni en el reintento.


class AITestSource(BaseModel):
    title: str
    url: str
    method: ContentMethod
    partial: bool
    chars: int


class AITestResponse(BaseModel):
    keyword: str
    model: str
    edition: date
    total_articles: int
    candidates: list[AITestCandidate]
    unscored: int  # Candidatos que quedaron sin puntaje.
    scoring_seconds: float | None
    summary: str | None
    summary_sources: list[AITestSource]
    summary_seconds: float | None


# -------------------------------------------------------------------- cálculo


class AIRunResponse(BaseModel):
    """Resultado del cálculo del modo IA sobre una edición (lo mismo que el paso "ai")."""

    edition: date
    users: int
    keywords: int
    keyword_scores: int
    matches: int
    summaries_created: int
    summaries_reused: int
    summaries_missing: int  # Secciones con noticias que quedaron sin resumen.
    fallback_keywords: int  # Temas calificados con el score semántico porque la IA falló.
    error: str | None  # Por qué se usó el respaldo; None si la IA respondió en todo.
