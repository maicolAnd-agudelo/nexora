"""Entidad Article: un titular de una edición."""

from datetime import date, datetime

from pydantic import BaseModel, Field

from nexora.core.ids import new_id


class Article(BaseModel):
    id: str = Field(default_factory=new_id)
    edition: date
    url: str
    title: str
    description: str | None = None
    published_at: datetime
    source_id: str
    source_name: str
    sections: list[str] = Field(default_factory=list)
    collected_at: datetime
