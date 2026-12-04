"""Esquemas de la API de recolección."""

from datetime import date, datetime

from pydantic import BaseModel, Field

from nexora.modules.scraping.models import DiscardReason, FeedStatus, ScrapingRun


class ScrapingRunResponse(ScrapingRun):
    """Representación pública de una ejecución."""


class PreviewItem(BaseModel):
    title: str | None
    url: str | None
    published_at: datetime | None
    sections: list[str]
    accepted: bool
    discard_reason: DiscardReason | None = None


class FeedPreview(BaseModel):
    feed_id: str
    feed_url: str
    section: str | None
    status: FeedStatus
    error: str | None = None
    items: list[PreviewItem] = Field(default_factory=list)


class SourcePreview(BaseModel):
    source_id: str
    source_name: str
    edition: date
    window_start: datetime
    window_end: datetime
    feeds: list[FeedPreview]
