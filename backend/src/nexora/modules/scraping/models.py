"""Registro de ejecuciones de recolección y procesamiento."""

from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, Field

from nexora.core.ids import new_id


class RunKind(StrEnum):
    COLLECTION = "collection"
    PROCESSING = "processing"


class RunStatus(StrEnum):
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"


class FeedStatus(StrEnum):
    OK = "ok"
    ERROR = "error"


class DiscardReason(StrEnum):
    NO_DATE = "no_date"
    OUT_OF_WINDOW = "out_of_window"
    INVALID = "invalid"


class FeedRunResult(BaseModel):
    source_id: str
    source_name: str
    feed_id: str
    feed_url: str
    status: FeedStatus = FeedStatus.OK
    found: int = 0
    new: int = 0
    duplicates: int = 0
    discarded: dict[str, int] = Field(default_factory=dict)
    error: str | None = None


class ScrapingRun(BaseModel):
    id: str = Field(default_factory=new_id)
    kind: RunKind
    edition: date
    started_at: datetime
    finished_at: datetime
    status: RunStatus
    feeds: list[FeedRunResult] = Field(default_factory=list)
