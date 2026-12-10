"""Convierte el contenido del correo en HTML y texto con las plantillas Jinja2."""

from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from nexora.modules.deliveries.digest import Digest

TEMPLATES_DIR = Path(__file__).parent / "templates"

# Autoescape en .html: los titulares vienen de fuentes externas.
# StrictUndefined: una variable mal escrita en la plantilla falla en vez de quedar vacía.
_environment = Environment(
    loader=FileSystemLoader(TEMPLATES_DIR),
    autoescape=select_autoescape(["html"]),
    undefined=StrictUndefined,
    trim_blocks=True,
    lstrip_blocks=True,
)


@dataclass(frozen=True, slots=True)
class RenderedEmail:
    subject: str
    html: str
    text: str


def _plural(count: int, word: str) -> str:
    return f"{count} {word}{'' if count == 1 else 's'}"


def _summary(digest: Digest) -> str:
    if digest.total_articles == 0:
        return "Hoy no encontramos noticias para tus palabras clave."
    return f"Encontramos {_plural(digest.total_articles, 'noticia')} para tus palabras clave."


def _preheader(digest: Digest) -> str:
    """Texto que Gmail muestra junto al asunto en la bandeja de entrada."""
    with_news = [section.keyword for section in digest.sections if section.items]
    if not with_news:
        return _summary(digest)
    return f"{_plural(digest.total_articles, 'noticia')} sobre {', '.join(with_news)}"


def render_digest(digest: Digest) -> RenderedEmail:
    subject = f"Nexora · Tus noticias del {digest.edition_label}"
    context = {
        "digest": digest,
        "subject": subject,
        "summary": _summary(digest),
        "preheader": _preheader(digest),
    }
    return RenderedEmail(
        subject=subject,
        html=_environment.get_template("daily.html").render(context),
        text=_environment.get_template("daily.txt").render(context),
    )
