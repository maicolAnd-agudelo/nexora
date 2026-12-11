"""Colecciones de datos de Nexora."""

from enum import StrEnum


class Collection(StrEnum):
    """Cada colección se guarda en un archivo `<valor>.json` dentro de DATA_DIR."""

    # Permanentes
    USERS = "users"
    SOURCES = "sources"
    AI_CONFIG = "ai_config"

    # Edición diaria (se borran al terminar el procesamiento de la edición)
    ARTICLES = "articles"
    KEYWORD_SCORES = "keyword_scores"
    MATCHES = "matches"
    ARTICLE_CONTENTS = "article_contents"
    SUMMARIES = "summaries"

    # Monitoreo (retención configurable de varios días)
    DELIVERIES = "deliveries"
    SCRAPING_RUNS = "scraping_runs"
    PROCESSING_RUNS = "processing_runs"
