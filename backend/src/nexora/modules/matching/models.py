"""Scores y coincidencias de una edición."""

from datetime import date, datetime

from pydantic import BaseModel, Field

from nexora.core.enums import KeywordType, SubscriptionMode
from nexora.core.ids import new_id


class KeywordScore(BaseModel):
    """Score de una pareja (palabra clave normalizada, titular). Uno por palabra única."""

    id: str = Field(default_factory=new_id)
    edition: date
    mode: SubscriptionMode
    keyword_type: KeywordType = KeywordType.TOPIC
    keyword: str  # Normalizada: minúsculas y sin tildes.
    article_id: str
    model: str  # "literal" para las palabras exactas.
    similarity: float | None  # None en las palabras exactas y en el modo IA.
    semantic_score: float | None
    literal_match: bool
    score: float
    computed_at: datetime


class Match(BaseModel):
    """Un titular que superó el umbral de un usuario para una de sus palabras clave."""

    id: str = Field(default_factory=new_id)
    edition: date
    mode: SubscriptionMode
    user_id: str
    keyword_type: KeywordType = KeywordType.TOPIC
    keyword: str  # Tal como la escribió el usuario.
    article_id: str
    score: float
    literal_match: bool = False
    semantic_score: float | None = None
    # Modo IA: el resumen de la sección (KeywordSummary). None si no hubo resumen.
    summary_id: str | None = None
    created_at: datetime
