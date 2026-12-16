"""Coincidencias y resúmenes de los usuarios en modo IA, dentro del procesamiento diario.

Temas: preselección local, score con IA (con reintento de ids omitidos y regla de
sección) y el umbral de cada usuario. Nombres exactos: coincidencia literal, como en el
modo semántico. Cada sección con noticias lleva un resumen, compartido entre usuarios
con la misma palabra clave y las mismas noticias.

Si la IA falla (no configurada, caída o lenta) se deja de llamar en ese procesamiento:
los temas que faltan usan el score semántico de la preselección y las secciones sin
resumen llevan una nota en el correo.
"""

import asyncio
import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime

from nexora.core.clock import utc_now
from nexora.core.config import Settings
from nexora.core.editions import current_edition
from nexora.core.enums import KeywordType, SubscriptionMode
from nexora.core.locks import TaskName, task_lock
from nexora.infrastructure.ai import AIError, AIProvider
from nexora.infrastructure.embeddings import EmbedderProvider
from nexora.modules.ai.engine import Candidate, preselect, score_with_ai, summarize
from nexora.modules.ai.models import AIConfig, KeywordSummary
from nexora.modules.ai.prompts import SummaryItem
from nexora.modules.ai.provider import NOT_CONFIGURED, ProviderFactory
from nexora.modules.ai.repository import AIConfigRepository, SummaryRepository
from nexora.modules.articles.models import Article
from nexora.modules.articles.repository import ArticleRepository
from nexora.modules.contents.service import ContentService
from nexora.modules.matching.models import KeywordScore, Match
from nexora.modules.matching.repository import MatchingRepository
from nexora.modules.matching.rules import (
    ScoreKey,
    matches_for,
    score_exacts,
    subscribed_users,
    unique_exacts,
    unique_topics,
)
from nexora.modules.matching.text import article_text, normalize_text
from nexora.modules.users.repository import UserRepository

log = logging.getLogger(__name__)

MODE = SubscriptionMode.AI
AI_MATCHING_BUSY = "Ya hay un cálculo de coincidencias en curso."

# Un resumen se identifica por la palabra clave y el conjunto exacto de noticias.
type SummaryKey = tuple[KeywordType, str, tuple[str, ...]]


@dataclass(slots=True)
class AIRunResult:
    edition: date | None = None
    users: int = 0
    keywords: int = 0
    keyword_scores: int = 0
    matches: int = 0
    summaries_created: int = 0
    summaries_reused: int = 0
    summaries_missing: int = 0  # Secciones con noticias que quedaron sin resumen.
    fallback_keywords: int = 0  # Temas calificados con el score semántico.
    errors: list[str] = field(default_factory=list)

    def summary(self) -> dict[str, int]:
        return {
            "users": self.users,
            "keywords": self.keywords,
            "keyword_scores": self.keyword_scores,
            "matches": self.matches,
            "summaries_created": self.summaries_created,
            "summaries_reused": self.summaries_reused,
            "summaries_missing": self.summaries_missing,
            "fallback_keywords": self.fallback_keywords,
        }

    @property
    def error(self) -> str | None:
        return " ".join(self.errors) or None


class _Session:
    """El proveedor de IA de un procesamiento. Tras el primer error no se vuelve a usar."""

    def __init__(self, config: AIConfig, factory: ProviderFactory, result: AIRunResult) -> None:
        self.config = config
        self._result = result
        self.provider: AIProvider | None = None
        if config.configured:
            self.provider = factory(config)
        else:
            result.errors.append(NOT_CONFIGURED)

    def fail(self, exc: Exception) -> None:
        message = f"La IA dejó de responder y se usó el respaldo: {exc}"
        log.warning(message)
        self._result.errors.append(message)
        self.close()

    def close(self) -> None:
        if self.provider is not None:
            self.provider.close()
            self.provider = None


class AIMatchingService:
    def __init__(
        self,
        configs: AIConfigRepository,
        articles: ArticleRepository,
        users: UserRepository,
        matching: MatchingRepository,
        summaries: SummaryRepository,
        contents: ContentService,
        settings: Settings,
        embedder_provider: EmbedderProvider,
        provider_factory: ProviderFactory,
        now: Callable[[], datetime] = utc_now,
    ) -> None:
        self._configs = configs
        self._articles = articles
        self._users = users
        self._matching = matching
        self._summaries = summaries
        self._contents = contents
        self._settings = settings
        self._embedder_provider = embedder_provider
        self._provider_factory = provider_factory
        self._now = now

    async def run(self, edition: date | None = None) -> AIRunResult:
        """Calcula y guarda los scores, coincidencias y resúmenes del modo IA.

        Sin edición, usa la edición en curso (como POST /matching/run). Comparte el bloqueo
        del cálculo semántico: un solo cálculo a la vez entre la API, el worker y el cron.
        Lanza excepción solo por fallos ajenos a la IA (por ejemplo, los embeddings).
        """
        target = edition or current_edition(self._settings, self._now())
        with task_lock(self._settings, TaskName.MATCHING, AI_MATCHING_BUSY):
            result = await self._run(target)
        result.edition = target
        return result

    async def _run(self, edition: date) -> AIRunResult:
        result = AIRunResult()
        users = subscribed_users(self._users.list_all(), MODE)
        result.users = len(users)
        if not users:
            self._matching.replace(edition, MODE, [], [])
            return result

        now = self._now()
        articles = self._articles.list_by_edition(edition)
        texts = [article_text(article.title, article.description) for article in articles]
        topics, min_thresholds = unique_topics(users)
        exacts = unique_exacts(users)
        result.keywords = len(topics) + len(exacts)

        config = self._configs.get()
        session = _Session(config, self._provider_factory, result)
        try:
            scores = await self._score_topics(
                topics, min_thresholds, articles, edition, now, session, result
            )
            scores.update(score_exacts(exacts, articles, texts, edition, MODE, now))

            matches: list[Match] = []
            for user in users:
                matches.extend(matches_for(user, scores, edition, MODE, now)[0])

            by_id = {article.id: article for article in articles}
            matches = await self._summarize(edition, matches, by_id, now, session, result)
        finally:
            session.close()

        stored = [score for group in scores.values() for score in group]
        self._matching.replace(edition, MODE, stored, matches)
        result.keyword_scores = len(stored)
        result.matches = len(matches)
        return result

    # --------------------------------------------------------------------- score

    async def _score_topics(
        self,
        topics: dict[str, str],
        min_thresholds: dict[str, int],
        articles: list[Article],
        edition: date,
        now: datetime,
        session: _Session,
        result: AIRunResult,
    ) -> dict[ScoreKey, list[KeywordScore]]:
        scores: dict[ScoreKey, list[KeywordScore]] = {
            (KeywordType.TOPIC, key): [] for key in topics
        }
        if not topics or not articles:
            return scores

        model_name = self._settings.embeddings_model
        keywords = list(dict.fromkeys(topics.values()))
        candidates = await asyncio.to_thread(
            preselect,
            self._embedder_provider(model_name),
            model_name,
            keywords,
            articles,
            session.config.candidates_per_keyword,
        )

        for key, keyword in topics.items():
            group = candidates[keyword]
            ai_scores: dict[str, int | None] | None = None
            if session.provider is not None:
                try:
                    ai_scores = await asyncio.to_thread(
                        score_with_ai,
                        session.provider,
                        keyword,
                        group,
                        session.config.section_match_floor,
                    )
                except AIError as exc:
                    session.fail(exc)
            if ai_scores is None:
                result.fallback_keywords += 1

            for candidate in group:
                score, model = self._topic_score(candidate, ai_scores, session.config, model_name)
                if score is None or score < min_thresholds[key]:
                    continue
                scores[(KeywordType.TOPIC, key)].append(
                    KeywordScore(
                        edition=edition,
                        mode=MODE,
                        keyword_type=KeywordType.TOPIC,
                        keyword=key,
                        article_id=candidate.article.id,
                        model=model,
                        similarity=None,
                        semantic_score=candidate.semantic_score,
                        literal_match=candidate.literal_match,
                        score=float(score),
                        computed_at=now,
                    )
                )
        return scores

    @staticmethod
    def _topic_score(
        candidate: Candidate,
        ai_scores: dict[str, int | None] | None,
        config: AIConfig,
        embeddings_model: str,
    ) -> tuple[float | None, str]:
        """Score de IA, o el semántico de la preselección si la IA no respondió."""
        if ai_scores is not None:
            return ai_scores.get(candidate.article.id), config.model
        # Respaldo: como el modo semántico, 100 si la palabra aparece literalmente.
        score = 100.0 if candidate.literal_match else candidate.semantic_score
        return score, embeddings_model

    # ------------------------------------------------------------------ resumen

    async def _summarize(
        self,
        edition: date,
        matches: list[Match],
        articles: dict[str, Article],
        now: datetime,
        session: _Session,
        result: AIRunResult,
    ) -> list[Match]:
        """Asigna a cada coincidencia el resumen de su sección, creándolo si hace falta."""
        sections: dict[tuple[str, KeywordType, str], list[Match]] = {}
        for match in matches:
            if match.article_id in articles:
                key = (match.user_id, match.keyword_type, match.keyword)
                sections.setdefault(key, []).append(match)

        limit = session.config.articles_per_summary
        wanted: dict[tuple[str, KeywordType, str], SummaryKey] = {}
        keywords: dict[SummaryKey, str] = {}
        for (user_id, keyword_type, keyword), found in sections.items():
            chosen = _summary_articles(keyword_type, found, articles, limit)
            summary_key = (keyword_type, normalize_text(keyword), tuple(sorted(chosen)))
            wanted[(user_id, keyword_type, keyword)] = summary_key
            keywords.setdefault(summary_key, keyword)

        existing = {
            _key_of(summary): summary for summary in self._summaries.list_by_edition(edition)
        }
        ready: dict[SummaryKey, KeywordSummary] = {}
        for summary_key in keywords:
            if summary_key in existing:
                ready[summary_key] = existing[summary_key]
                result.summaries_reused += 1

        pending = [summary_key for summary_key in keywords if summary_key not in ready]
        created = await self._create_summaries(edition, pending, keywords, articles, now, session)
        result.summaries_created = len(created)
        result.summaries_missing = len(pending) - len(created)
        ready |= created
        self._summaries.add_many(list(created.values()))

        assigned: list[Match] = []
        for match in matches:
            summary_key = wanted.get((match.user_id, match.keyword_type, match.keyword))
            summary = ready.get(summary_key) if summary_key is not None else None
            assigned.append(
                match.model_copy(update={"summary_id": summary.id}) if summary else match
            )
        return assigned

    async def _create_summaries(
        self,
        edition: date,
        pending: Sequence[SummaryKey],
        keywords: dict[SummaryKey, str],
        articles: dict[str, Article],
        now: datetime,
        session: _Session,
    ) -> dict[SummaryKey, KeywordSummary]:
        if not pending or session.provider is None:
            return {}

        needed = list(dict.fromkeys(article_id for key in pending for article_id in key[2]))
        contents = await self._contents.fetch(edition, [articles[i] for i in needed])

        created: dict[SummaryKey, KeywordSummary] = {}
        for summary_key in pending:
            if session.provider is None:
                break
            keyword_type, normalized, article_ids = summary_key
            items = [
                SummaryItem(
                    title=articles[article_id].title,
                    source_name=articles[article_id].source_name,
                    text=contents[article_id].text,
                )
                for article_id in article_ids
            ]
            try:
                text = await asyncio.to_thread(
                    summarize,
                    session.provider,
                    keywords[summary_key],
                    items,
                    session.config.max_chars_per_article,
                )
            except AIError as exc:
                session.fail(exc)
                break
            created[summary_key] = KeywordSummary(
                edition=edition,
                keyword_type=keyword_type,
                keyword=normalized,
                article_ids=list(article_ids),
                text=text,
                model=session.config.model,
                created_at=now,
            )
        return created


def _summary_articles(
    keyword_type: KeywordType,
    found: list[Match],
    articles: dict[str, Article],
    limit: int,
) -> list[str]:
    """Las noticias del resumen: las de mejor score en los temas, las más recientes en los
    nombres exactos (todas tienen el mismo score)."""
    if keyword_type == KeywordType.EXACT:
        ordered = sorted(
            found, key=lambda match: -articles[match.article_id].published_at.timestamp()
        )
    else:
        ordered = sorted(
            found,
            key=lambda match: (-match.score, -articles[match.article_id].published_at.timestamp()),
        )
    return list(dict.fromkeys(match.article_id for match in ordered))[:limit]


def _key_of(summary: KeywordSummary) -> SummaryKey:
    return (summary.keyword_type, summary.keyword, tuple(sorted(summary.article_ids)))
