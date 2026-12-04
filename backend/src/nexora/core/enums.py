"""Enumeraciones compartidas."""

from enum import StrEnum


class SourceType(StrEnum):
    RSS = "rss"
    HTML = "html"


class UserRole(StrEnum):
    ADMIN = "admin"
    SUBSCRIBER = "subscriber"


class SubscriptionMode(StrEnum):
    SEMANTIC = "semantic"
    AI = "ai"
