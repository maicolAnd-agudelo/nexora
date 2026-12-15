"""Reglas de coincidencia compartidas por el modo semántico y el modo IA.

Qué usuarios entran, qué palabras se calculan una sola vez, cómo se buscan los nombres
exactos y cómo se aplica el umbral de cada usuario.
"""

from collections.abc import Sequence
from datetime import date, datetime

from nexora.core.enums import KeywordType, SubscriptionMode
from nexora.modules.articles.models import Article
from nexora.modules.matching.models import KeywordScore, Match
from nexora.modules.matching.text import contains_keyword, normalize_text
from nexora.modules.users.models import User

LITERAL_MODEL = "literal"

type ScoreKey = tuple[KeywordType, str]


def subscribed_users(users: Sequence[User], mode: SubscriptionMode) -> list[User]:
    """Usuarios activos con suscripción en el modo indicado."""
    return [
        user
        for user in users
        if user.enabled and user.subscription is not None and user.subscription.mode == mode
    ]


def unique_topics(users: Sequence[User]) -> tuple[dict[str, str], dict[str, int]]:
    """Temas normalizados → texto representativo, y el umbral más bajo de cada uno."""
    topics: dict[str, str] = {}
    min_thresholds: dict[str, int] = {}
    for user in users:
        assert user.subscription is not None
        for keyword in user.subscription.keywords:
            key = normalize_text(keyword)
            topics.setdefault(key, keyword)
            min_thresholds[key] = min(min_thresholds.get(key, 100), user.subscription.threshold)
    return topics, min_thresholds


def unique_exacts(users: Sequence[User]) -> dict[str, str]:
    """Nombres exactos normalizados → texto representativo."""
    exacts: dict[str, str] = {}
    for user in users:
        assert user.subscription is not None
        for keyword in user.subscription.exact_keywords:
            exacts.setdefault(normalize_text(keyword), keyword)
    return exacts


def score_exacts(
    exacts: dict[str, str],
    articles: Sequence[Article],
    texts: Sequence[str],
    edition: date,
    mode: SubscriptionMode,
    now: datetime,
) -> dict[ScoreKey, list[KeywordScore]]:
    """Nombres exactos: solo coincidencia literal, sin modelo."""
    result: dict[ScoreKey, list[KeywordScore]] = {}
    for key, keyword in exacts.items():
        result[(KeywordType.EXACT, key)] = [
            KeywordScore(
                edition=edition,
                mode=mode,
                keyword_type=KeywordType.EXACT,
                keyword=key,
                article_id=article.id,
                model=LITERAL_MODEL,
                similarity=None,
                semantic_score=None,
                literal_match=True,
                score=100.0,
                computed_at=now,
            )
            for article, text in zip(articles, texts, strict=True)
            if contains_keyword(keyword, text)
        ]
    return result


def matches_for(
    user: User,
    scores: dict[ScoreKey, list[KeywordScore]],
    edition: date,
    mode: SubscriptionMode,
    now: datetime,
) -> tuple[list[Match], list[str]]:
    """Coincidencias de un usuario y sus palabras clave sin noticias."""
    subscription = user.subscription
    assert subscription is not None

    matches: list[Match] = []
    without_news: list[str] = []
    groups = (
        (KeywordType.TOPIC, subscription.keywords),
        (KeywordType.EXACT, subscription.exact_keywords),
    )
    for keyword_type, keywords in groups:
        for keyword in keywords:
            candidates = scores.get((keyword_type, normalize_text(keyword)), [])
            # A los nombres exactos no les aplica el umbral: aparecen o no aparecen.
            found = (
                candidates
                if keyword_type == KeywordType.EXACT
                else [score for score in candidates if score.score >= subscription.threshold]
            )
            if not found:
                without_news.append(keyword)
            matches.extend(
                Match(
                    edition=edition,
                    mode=mode,
                    user_id=user.id,
                    keyword_type=keyword_type,
                    keyword=keyword,
                    article_id=score.article_id,
                    score=score.score,
                    literal_match=score.literal_match,
                    semantic_score=score.semantic_score,
                    created_at=now,
                )
                for score in found
            )
    return matches, without_news
