"""Normalización de texto y coincidencia literal de palabras clave."""

import re
import unicodedata


def normalize_text(text: str) -> str:
    """Minúsculas, sin tildes y con espacios simples: 'Fútbol  ÁRBITRO' → 'futbol arbitro'."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    without_marks = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(without_marks.split())


def contains_keyword(keyword: str, text: str) -> bool:
    """La palabra clave aparece como palabra completa: 'tenis' no coincide con 'tenista'."""
    normalized_keyword = normalize_text(keyword)
    if not normalized_keyword:
        return False
    pattern = rf"(?<!\w){re.escape(normalized_keyword)}(?!\w)"
    return re.search(pattern, normalize_text(text)) is not None


def article_text(title: str, description: str | None) -> str:
    """Texto de un titular que se compara con las palabras clave."""
    return f"{title}. {description}" if description else title
