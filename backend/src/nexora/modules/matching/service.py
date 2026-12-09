"""Cálculo de similitud y coincidencias entre palabras clave y titulares."""

import threading
from collections.abc import Callable, Sequence
from datetime import date, datetime

import numpy as np

from nexora.core.clock import utc_now
from nexora.core.config import Settings
from nexora.core.editions import current_edition
from nexora.core.enums import SubscriptionMode
from nexora.core.exceptions import ConflictError
from nexora.infrastructure.embeddings import (
    BaseEmbedder,
    EmbedderProvider,
    cosine_similarities,
    get_profile,
)
from nexora.modules.articles.repository import ArticleRepository
from nexora.modules.matching.models import KeywordScore, Match
from nexora.modules.matching.repository import MatchingRepository
from nexora.modules.matching.schemas import (
    KeywordTestItem,
    KeywordTestRequest,
    KeywordTestResponse,
    MatchDetail,
    MatchingRunResult,
    SimilarityStats,
    UserMatchSummary,
)
from nexora.modules.matching.text import article_text, contains_keyword, normalize_text
from nexora.modules.users.models import User
from nexora.modules.users.repository import UserRepository

# Un solo cálculo a la vez por proceso: evita que dos ejecuciones pisen los resultados.
_run_lock = threading.Lock()


def _round(value: float) -> float:
    return round(float(value), 4)


def _similarity_matrix(
    embedder: BaseEmbedder, keywords: Sequence[str], texts: Sequence[str]
) -> np.ndarray:
    """Fila i = similitud de la palabra clave i con cada texto."""
    passages = embedder.embed_passages(texts)
    queries = embedder.embed_queries(keywords)
    return np.vstack([cosine_similarities(query, passages) for query in queries])


class MatchingService:
    """Sus métodos usan CPU: llamarlos fuera del hilo de eventos (asyncio.to_thread)."""

    def __init__(
        self,
        articles: ArticleRepository,
        users: UserRepository,
        matching: MatchingRepository,
        settings: Settings,
        embedder_provider: EmbedderProvider,
        now: Callable[[], datetime] = utc_now,
    ) -> None:
        self._articles = articles
        self._users = users
        self._matching = matching
        self._settings = settings
        self._embedder_provider = embedder_provider
        self._now = now

    # -------------------------------------------------------------------- prueba

    def test_keyword(self, request: KeywordTestRequest) -> KeywordTestResponse:
        """Compara una palabra clave con los titulares de una edición, sin guardar nada."""
        edition = request.edition or current_edition(self._settings)
        model_name = request.model or self._settings.embeddings_model
        articles = self._articles.list_by_edition(edition)

        if not articles:
            return KeywordTestResponse(
                keyword=request.keyword,
                model=model_name,
                edition=edition,
                total_articles=0,
                stats=None,
                results=[],
            )

        profile = get_profile(model_name)
        texts = [article_text(article.title, article.description) for article in articles]
        embedder = self._embedder_provider(model_name)
        similarities = _similarity_matrix(embedder, [request.keyword], texts)[0]

        ranked = sorted(
            zip(articles, texts, similarities, strict=True),
            key=lambda item: float(item[2]),
            reverse=True,
        )
        results = []
        for article, text, similarity in ranked[: request.limit]:
            semantic_score = profile.to_score(float(similarity))
            literal = contains_keyword(request.keyword, text)
            results.append(
                KeywordTestItem(
                    article_id=article.id,
                    title=article.title,
                    source_name=article.source_name,
                    sections=article.sections,
                    url=article.url,
                    similarity=_round(similarity),
                    semantic_score=semantic_score,
                    literal_match=literal,
                    score=100.0 if literal else semantic_score,
                )
            )

        return KeywordTestResponse(
            keyword=request.keyword,
            model=model_name,
            edition=edition,
            total_articles=len(articles),
            stats=SimilarityStats(
                minimum=_round(np.min(similarities)),
                median=_round(np.median(similarities)),
                p90=_round(np.percentile(similarities, 90)),
                maximum=_round(np.max(similarities)),
            ),
            results=results,
        )

    # ------------------------------------------------------------------- cálculo

    def run_semantic(self, edition: date | None = None) -> MatchingRunResult:
        """Calcula scores y coincidencias de los usuarios en modo semántico."""
        if not _run_lock.acquire(blocking=False):
            raise ConflictError("Ya hay un cálculo de coincidencias en curso.")
        try:
            return self._run_semantic(edition or current_edition(self._settings, self._now()))
        finally:
            _run_lock.release()

    def _run_semantic(self, edition: date) -> MatchingRunResult:
        mode = SubscriptionMode.SEMANTIC
        model_name = self._settings.embeddings_model
        profile = get_profile(model_name)
        now = self._now()

        users = self._subscribed_users(mode)
        keywords, min_thresholds = self._unique_keywords(users)
        articles = self._articles.list_by_edition(edition)

        # Score de cada palabra única; solo se guardan los que alguien puede necesitar.
        scores_by_keyword: dict[str, list[KeywordScore]] = {key: [] for key in keywords}
        if articles and keywords:
            texts = [article_text(article.title, article.description) for article in articles]
            keys = list(keywords)
            matrix = _similarity_matrix(
                self._embedder_provider(model_name), [keywords[key] for key in keys], texts
            )
            for key, row in zip(keys, matrix, strict=True):
                for article, text, similarity in zip(articles, texts, row, strict=True):
                    semantic_score = profile.to_score(float(similarity))
                    literal = contains_keyword(keywords[key], text)
                    score = 100.0 if literal else semantic_score
                    if score < min_thresholds[key]:
                        continue
                    scores_by_keyword[key].append(
                        KeywordScore(
                            edition=edition,
                            mode=mode,
                            keyword=key,
                            article_id=article.id,
                            model=model_name,
                            similarity=_round(similarity),
                            semantic_score=semantic_score,
                            literal_match=literal,
                            score=score,
                            computed_at=now,
                        )
                    )

        # Coincidencias: el umbral de cada usuario sobre los scores ya calculados.
        matches: list[Match] = []
        summaries: list[UserMatchSummary] = []
        for user in users:
            subscription = user.subscription
            assert subscription is not None
            user_matches = 0
            without_news: list[str] = []
            for keyword in subscription.keywords:
                found = [
                    score
                    for score in scores_by_keyword[normalize_text(keyword)]
                    if score.score >= subscription.threshold
                ]
                if not found:
                    without_news.append(keyword)
                for score in found:
                    matches.append(
                        Match(
                            edition=edition,
                            mode=mode,
                            user_id=user.id,
                            keyword=keyword,
                            article_id=score.article_id,
                            score=score.score,
                            created_at=now,
                        )
                    )
                    user_matches += 1
            summaries.append(
                UserMatchSummary(
                    user_id=user.id,
                    email=user.email,
                    matches=user_matches,
                    keywords_without_news=without_news,
                )
            )

        stored_scores = [score for scores in scores_by_keyword.values() for score in scores]
        self._matching.replace(edition, mode, stored_scores, matches)

        return MatchingRunResult(
            edition=edition,
            mode=mode,
            model=model_name,
            articles=len(articles),
            keywords=len(keywords),
            keyword_scores=len(stored_scores),
            matches=len(matches),
            users=summaries,
        )

    # ------------------------------------------------------------------ consulta

    def list_matches(
        self, edition: date | None = None, user_id: str | None = None
    ) -> list[MatchDetail]:
        target = edition or current_edition(self._settings, self._now())
        articles = {article.id: article for article in self._articles.list_by_edition(target)}

        details = []
        for match in self._matching.list_matches(target, user_id):
            article = articles.get(match.article_id)
            if article is None:
                continue
            details.append(
                MatchDetail(
                    **match.model_dump(),
                    title=article.title,
                    url=article.url,
                    source_name=article.source_name,
                    sections=article.sections,
                    published_at=article.published_at,
                )
            )
        return sorted(
            details,
            key=lambda detail: (detail.user_id, detail.keyword.casefold(), -detail.score),
        )

    # ------------------------------------------------------------------ privados

    def _subscribed_users(self, mode: SubscriptionMode) -> list[User]:
        return [
            user
            for user in self._users.list_all()
            if user.enabled and user.subscription is not None and user.subscription.mode == mode
        ]

    @staticmethod
    def _unique_keywords(users: list[User]) -> tuple[dict[str, str], dict[str, int]]:
        """Palabras normalizadas → texto representativo, y el umbral más bajo de cada una."""
        keywords: dict[str, str] = {}
        min_thresholds: dict[str, int] = {}
        for user in users:
            assert user.subscription is not None
            for keyword in user.subscription.keywords:
                key = normalize_text(keyword)
                keywords.setdefault(key, keyword)
                min_thresholds[key] = min(min_thresholds.get(key, 100), user.subscription.threshold)
        return keywords, min_thresholds
