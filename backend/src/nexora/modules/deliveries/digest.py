"""Contenido del correo diario: qué noticias van, en qué orden y con qué datos.

No sabe nada de HTML: el renderer decide cómo se ve.
"""

from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from nexora.core.enums import KeywordType, SubscriptionMode
from nexora.modules.ai.models import KeywordSummary
from nexora.modules.articles.models import Article
from nexora.modules.matching.models import Match
from nexora.modules.users.models import User

MONTHS = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)
DESCRIPTION_LIMIT = 280
EXACT_LABEL = "Mención exacta"
SUMMARY_NOT_AVAILABLE = "Resumen no disponible hoy."


# -------------------------------------------------------------------- formato


def edition_label(edition: date) -> str:
    """10 de diciembre de 2026, sin depender del locale del sistema."""
    return f"{edition.day} de {MONTHS[edition.month - 1]} de {edition.year}"


def time_label(moment: datetime, tz: ZoneInfo) -> str:
    """10 dic · 3:15 p. m., en la zona horaria de la instalación."""
    local = moment.astimezone(tz)
    hour = local.hour % 12 or 12
    period = "a. m." if local.hour < 12 else "p. m."
    return f"{local.day} {MONTHS[local.month - 1][:3]} · {hour}:{local.minute:02d} {period}"


def shorten(text: str, limit: int = DESCRIPTION_LIMIT) -> str:
    """Recorta en un límite de palabra y agrega puntos suspensivos."""
    clean = " ".join(text.split())
    if len(clean) <= limit:
        return clean
    chunk = clean[: limit + 1]
    cut = chunk.rsplit(" ", 1)[0] if " " in chunk else clean[:limit]
    return cut.rstrip(" ,.;:") + "…"


def summary_disclaimer(count: int) -> str:
    noticias = "noticia" if count == 1 else "noticias"
    return f"Resumen generado con IA a partir de {count} {noticias}; puede contener imprecisiones."


def safe_url(url: str) -> str | None:
    """Solo enlaces http(s): una URL "javascript:" de un feed no llega al correo."""
    return url if url.lower().startswith(("http://", "https://")) else None


# ------------------------------------------------------------------ contenido


@dataclass(frozen=True, slots=True)
class DigestItem:
    title: str
    url: str | None
    source_name: str
    sections: list[str]
    published: str
    description: str
    label: str | None  # Solo las palabras exactas llevan etiqueta.


@dataclass(frozen=True, slots=True)
class DigestSection:
    keyword: str
    keyword_type: KeywordType
    items: list[DigestItem]
    hidden: int  # Noticias que coinciden pero no caben por el límite.
    # Modo IA: el resumen de la sección y la nota que lo acompaña (el aviso de que lo
    # generó la IA, o que hoy no hay resumen). En el modo semántico ambos son None.
    summary: str | None = None
    summary_note: str | None = None


@dataclass(frozen=True, slots=True)
class Digest:
    user_name: str
    edition: date
    edition_label: str
    sections: list[DigestSection]
    total_articles: int  # Noticias distintas, aunque aparezcan en varias palabras clave.

    @property
    def keywords_without_news(self) -> list[str]:
        return [section.keyword for section in self.sections if not section.items]


def build_digest(
    user: User,
    edition: date,
    matches: list[Match],
    articles: dict[str, Article],
    tz: ZoneInfo,
    max_items: int,
    summaries: dict[str, KeywordSummary] | None = None,
) -> Digest:
    """Una sección por palabra clave: primero los temas y luego los nombres exactos.

    En el modo IA, cada sección con noticias lleva su resumen (por id en `summaries`).
    """
    subscription = user.subscription
    assert subscription is not None
    with_summary = subscription.mode == SubscriptionMode.AI

    grouped: dict[tuple[KeywordType, str], list[Match]] = {}
    for match in matches:
        if match.article_id in articles:
            grouped.setdefault((match.keyword_type, match.keyword.casefold()), []).append(match)

    sections: list[DigestSection] = []
    article_ids: set[str] = set()
    groups = (
        (KeywordType.TOPIC, subscription.keywords),
        (KeywordType.EXACT, subscription.exact_keywords),
    )
    for keyword_type, keywords in groups:
        for keyword in keywords:
            found = sorted(
                grouped.get((keyword_type, keyword.casefold()), []),
                key=lambda match: (
                    -match.score,
                    -articles[match.article_id].published_at.timestamp(),
                ),
            )
            article_ids.update(match.article_id for match in found)
            visible = found[:max_items]
            summary, note = (
                _summary_of(found, summaries or {}) if with_summary and found else (None, None)
            )
            sections.append(
                DigestSection(
                    keyword=keyword,
                    keyword_type=keyword_type,
                    items=[_item(match, articles[match.article_id], tz) for match in visible],
                    hidden=len(found) - len(visible),
                    summary=summary,
                    summary_note=note,
                )
            )

    return Digest(
        user_name=user.name,
        edition=edition,
        edition_label=edition_label(edition),
        sections=sections,
        total_articles=len(article_ids),
    )


def _summary_of(found: list[Match], summaries: dict[str, KeywordSummary]) -> tuple[str | None, str]:
    """El resumen de la sección y su nota; si no hay resumen, la nota lo dice."""
    summary_id = next((match.summary_id for match in found if match.summary_id), None)
    summary = summaries.get(summary_id) if summary_id else None
    if summary is None:
        return None, SUMMARY_NOT_AVAILABLE
    return summary.text, summary_disclaimer(len(summary.article_ids))


def _item(match: Match, article: Article, tz: ZoneInfo) -> DigestItem:
    return DigestItem(
        title=article.title,
        url=safe_url(article.url),
        source_name=article.source_name,
        sections=article.sections,
        published=time_label(article.published_at, tz),
        description=shorten(article.description or ""),
        label=EXACT_LABEL if match.keyword_type == KeywordType.EXACT else None,
    )
