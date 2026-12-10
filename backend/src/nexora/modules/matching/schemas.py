"""Esquemas de la API de coincidencias."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from nexora.core.enums import KeywordType, SubscriptionMode
from nexora.core.types import NonEmptyStr
from nexora.infrastructure.embeddings import SUPPORTED_MODELS

# ------------------------------------------------------------------------ prueba


class KeywordTestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    keyword: NonEmptyStr = Field(max_length=100)
    edition: date | None = None
    model: str | None = None
    limit: int = Field(default=20, ge=1, le=200)

    @field_validator("model")
    @classmethod
    def model_must_be_supported(cls, value: str | None) -> str | None:
        if value is not None and value not in SUPPORTED_MODELS:
            raise ValueError(f"Modelo no soportado. Opciones: {', '.join(SUPPORTED_MODELS)}.")
        return value


class KeywordTestItem(BaseModel):
    article_id: str
    title: str
    source_name: str
    sections: list[str]
    url: str
    similarity: float
    semantic_score: float
    literal_match: bool
    score: float


class SimilarityStats(BaseModel):
    """Distribución de la similitud en toda la edición: sirve para calibrar la escala."""

    minimum: float
    median: float
    p90: float
    maximum: float


class KeywordTestResponse(BaseModel):
    keyword: str
    model: str
    edition: date
    total_articles: int
    stats: SimilarityStats | None
    results: list[KeywordTestItem]


# ----------------------------------------------------------------------- cálculo


class UserMatchSummary(BaseModel):
    user_id: str
    email: str
    matches: int
    keywords_without_news: list[str]


class MatchingRunResult(BaseModel):
    edition: date
    mode: SubscriptionMode
    model: str
    articles: int
    keywords: int
    keyword_scores: int
    matches: int
    users: list[UserMatchSummary]


class MatchDetail(BaseModel):
    """Una coincidencia con los datos de su titular y la explicación de su score."""

    id: str
    edition: date
    mode: SubscriptionMode
    user_id: str
    keyword_type: KeywordType
    keyword: str
    score: float
    literal_match: bool
    semantic_score: float | None
    article_id: str
    title: str
    url: str
    source_name: str
    sections: list[str]
    published_at: datetime
