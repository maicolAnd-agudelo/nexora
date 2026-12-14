"""Extracción del texto principal de una noticia a partir de su HTML.

Primero el selector CSS configurado en el medio (exacto); si no hay selector o no
encuentra suficiente texto, trafilatura (genérico, por heurísticas).
"""

import re
from dataclasses import dataclass
from typing import Literal

import lxml.html
import trafilatura
from lxml.etree import ParserError

# Menos texto que esto se considera una extracción fallida (por ejemplo, un muro de pago).
MIN_TEXT_CHARS = 200

type ExtractionMethod = Literal["selector", "trafilatura"]


@dataclass(frozen=True, slots=True)
class ExtractedText:
    text: str
    method: ExtractionMethod


def _clean(text: str) -> str:
    """Une espacios repetidos dentro de cada párrafo y quita líneas vacías."""
    lines = (re.sub(r"\s+", " ", line).strip() for line in text.splitlines())
    return "\n\n".join(line for line in lines if line)


def extract_by_selector(html: str, selector: str) -> str | None:
    """Texto de los elementos que coinciden con el selector, en orden del documento."""
    try:
        tree = lxml.html.fromstring(html)
    except (ParserError, ValueError):
        return None
    # Cada elemento es un párrafo: sus saltos de línea internos son solo formato del HTML.
    paragraphs = (" ".join(element.text_content().split()) for element in tree.cssselect(selector))
    text = "\n\n".join(paragraph for paragraph in paragraphs if paragraph)
    return text or None


def extract_generic(html: str) -> str | None:
    text = trafilatura.extract(
        html,
        include_comments=False,
        include_tables=False,
        favor_precision=True,
    )
    return _clean(text) if text else None


def extract_article(
    html: str, selector: str | None = None, min_chars: int = MIN_TEXT_CHARS
) -> ExtractedText | None:
    """El texto principal de la noticia, o None si no se encontró suficiente texto."""
    if selector:
        text = extract_by_selector(html, selector)
        if text and len(text) >= min_chars:
            return ExtractedText(text=text, method="selector")

    text = extract_generic(html)
    if text and len(text) >= min_chars:
        return ExtractedText(text=text, method="trafilatura")
    return None
