"""Scores y coincidencias de una edición."""

from datetime import date, datetime

from pydantic import BaseModel, Field

from nexora.core.enums import SubscriptionMode
from nexora.core.ids import new_id


class KeywordScore(BaseModel):
    """Score de una pareja (palabra clave normalizada, titular). Uno por palabra única."""

    id: str = Field(default_factory=new_id)
    edition: date
    mode: SubscriptionMode
    keyword: str  # Normalizada: minúsculas y sin tildes.
    article_id: str
    model: str
    similarity: float
    semantic_score: float
    literal_match: bool
    score: float
    computed_at: datetime


class Match(BaseModel):
    """Un titular que superó el umbral de un usuario para una de sus palabras clave."""

    id: str = Field(default_factory=new_id)
    edition: date
    mode: SubscriptionMode
    user_id: str
    keyword: str  # Tal como la escribió el usuario.
    article_id: str
    score: float
    created_at: datetime
