"""Cálculo de similitud y coincidencias entre palabras clave y titulares."""

from collections.abc import Callable, Sequence
from datetime import date, datetime

import numpy as np

from nexora.core.clock import utc_now
from nexora.core.config import Settings
from nexora.core.editions import current_edition
from nexora.core.enums import KeywordType, SubscriptionMode
from nexora.core.locks import TaskName, task_lock
from nexora.infrastructure.embeddings import (
    BaseEmbedder,
    EmbedderProvider,
    cosine_similarities,
    get_profile,
)
from nexora.modules.articles.models import Article
from nexora.modules.articles.repository import ArticleRepository
from nexora.modules.matching.models import KeywordScore, Match
from nexora.modules.matching.repository import MatchingRepository
from nexora.modules.matching.rules import (
    LITERAL_MODEL,
    ScoreKey,
    matches_for,
    score_exacts,
    subscribed_users,
    unique_exacts,
    unique_topics,
)
from nexora.modules.matching.schemas import (
    KeywordTestItem,
    KeywordTestRequest,
    KeywordTestResponse,
    MatchDetail,
    MatchingRunResult,
    SimilarityStats,
    UserMatchSummary,
)
from nexora.modules.matching.text import article_text, contains_keyword
from nexora.modules.users.repository import UserRepository

__all__ = ["LITERAL_MODEL", "MATCHING_BUSY", "MatchingService"]

MATCHING_BUSY = "Ya hay un cálculo de coincidencias en curso."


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
        """Calcula scores y coincidencias de los usuarios en modo semántico.

        Un solo cálculo a la vez entre todos los procesos (API, worker y cron).
        """
        with task_lock(self._settings, TaskName.MATCHING, MATCHING_BUSY):
            return self._run_semantic(edition or current_edition(self._settings, self._now()))

    def _run_semantic(self, edition: date) -> MatchingRunResult:
        mode = SubscriptionMode.SEMANTIC
        model_name = self._settings.embeddings_model
        now = self._now()

        users = subscribed_users(self._users.list_all(), mode)
        topics, min_thresholds = unique_topics(users)
        exacts = unique_exacts(users)
        articles = self._articles.list_by_edition(edition)
        texts = [article_text(article.title, article.description) for article in articles]

        scores: dict[ScoreKey, list[KeywordScore]] = {}
        scores.update(
            self._score_topics(
                topics, min_thresholds, articles, texts, edition, mode, model_name, now
            )
        )
        scores.update(score_exacts(exacts, articles, texts, edition, mode, now))

        matches: list[Match] = []
        summaries: list[UserMatchSummary] = []
        for user in users:
            user_matches, without_news = matches_for(user, scores, edition, mode, now)
            matches.extend(user_matches)
            summaries.append(
                UserMatchSummary(
                    user_id=user.id,
                    email=user.email,
                    matches=len(user_matches),
                    keywords_without_news=without_news,
                )
            )

        stored_scores = [score for group in scores.values() for score in group]
        self._matching.replace(edition, mode, stored_scores, matches)

        return MatchingRunResult(
            edition=edition,
            mode=mode,
            model=model_name,
            articles=len(articles),
            keywords=len(topics) + len(exacts),
            keyword_scores=len(stored_scores),
            matches=len(matches),
            users=summaries,
        )

    def _score_topics(
        self,
        topics: dict[str, str],
        min_thresholds: dict[str, int],
        articles: list[Article],
        texts: list[str],
        edition: date,
        mode: SubscriptionMode,
        model_name: str,
        now: datetime,
    ) -> dict[ScoreKey, list[KeywordScore]]:
        """Temas: similitud semántica calibrada, o 100 si aparecen literalmente."""
        result: dict[ScoreKey, list[KeywordScore]] = {
            (KeywordType.TOPIC, key): [] for key in topics
        }
        if not articles or not topics:
            return result

        profile = get_profile(model_name)
        keys = list(topics)
        matrix = _similarity_matrix(
            self._embedder_provider(model_name), [topics[key] for key in keys], texts
        )
        for key, row in zip(keys, matrix, strict=True):
            for article, text, similarity in zip(articles, texts, row, strict=True):
                semantic_score = profile.to_score(float(similarity))
                literal = contains_keyword(topics[key], text)
                score = 100.0 if literal else semantic_score
                # Solo se guardan los scores que algún usuario puede necesitar.
                if score < min_thresholds[key]:
                    continue
                result[(KeywordType.TOPIC, key)].append(
                    KeywordScore(
                        edition=edition,
                        mode=mode,
                        keyword_type=KeywordType.TOPIC,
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
        return result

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
