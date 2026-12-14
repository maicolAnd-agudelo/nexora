"""Configuración, estado y prueba del modo IA."""

import asyncio
from collections.abc import Callable
from datetime import datetime
from time import perf_counter

from nexora.core.clock import utc_now
from nexora.core.config import Settings
from nexora.core.editions import current_edition
from nexora.infrastructure.ai import AIError
from nexora.infrastructure.embeddings import EmbedderProvider
from nexora.modules.ai.engine import preselect, score_with_ai, summarize
from nexora.modules.ai.models import AIConfig
from nexora.modules.ai.prompts import SummaryItem
from nexora.modules.ai.provider import (
    NOT_CONFIGURED,
    AINotConfiguredError,
    ProviderFactory,
    model_installed,
)
from nexora.modules.ai.repository import AIConfigRepository
from nexora.modules.ai.schemas import (
    AIConfigUpdate,
    AIStatus,
    AITestCandidate,
    AITestRequest,
    AITestResponse,
    AITestSource,
)
from nexora.modules.articles.repository import ArticleRepository
from nexora.modules.contents.service import ContentService


def _elapsed(start: float) -> float:
    return round(perf_counter() - start, 2)


def _score_or_minus_one(score: int | None) -> int:
    return -1 if score is None else score


class AIService:
    def __init__(
        self,
        configs: AIConfigRepository,
        articles: ArticleRepository,
        contents: ContentService,
        settings: Settings,
        embedder_provider: EmbedderProvider,
        provider_factory: ProviderFactory,
        now: Callable[[], datetime] = utc_now,
    ) -> None:
        self._configs = configs
        self._articles = articles
        self._contents = contents
        self._settings = settings
        self._embedder_provider = embedder_provider
        self._provider_factory = provider_factory
        self._now = now

    # ------------------------------------------------------------ configuración

    def get_config(self) -> AIConfig:
        return self._configs.get()

    def update_config(self, data: AIConfigUpdate) -> AIConfig:
        config = AIConfig.model_validate({**data.model_dump(), "updated_at": self._now()})
        return self._configs.save(config)

    # ------------------------------------------------------------------- estado

    def status(self) -> AIStatus:
        """Si el proveedor responde y si tiene instalado el modelo configurado."""
        config = self._configs.get()
        status = AIStatus(
            configured=config.configured,
            provider=config.provider,
            base_url=config.base_url,
            model=config.model,
            reachable=False,
            model_available=False,
            available_models=[],
            error=None if config.configured else NOT_CONFIGURED,
        )
        if not config.configured:
            return status

        provider = self._provider_factory(config)
        try:
            models = provider.list_models()
        except AIError as exc:
            return status.model_copy(update={"error": str(exc)})
        finally:
            provider.close()

        available = model_installed(config.model, models)
        return status.model_copy(
            update={
                "reachable": True,
                "available_models": models,
                "model_available": available,
                "error": None
                if available
                else f"El modelo {config.model} no está instalado en el proveedor.",
            }
        )

    # ------------------------------------------------------------------- prueba

    async def test(self, request: AITestRequest) -> AITestResponse:
        """Una palabra clave contra la edición: preselección, score con IA y resumen.

        No guarda scores ni resúmenes. Lanza AIError si la IA falla (el router da 502).
        """
        config = self._configs.get()
        if not config.configured:
            raise AINotConfiguredError()
        if request.model:
            config = config.model_copy(update={"model": request.model})

        edition = request.edition or current_edition(self._settings, self._now())
        articles = self._articles.list_by_edition(edition)
        response = AITestResponse(
            keyword=request.keyword,
            model=config.model,
            edition=edition,
            total_articles=len(articles),
            candidates=[],
            unscored=0,
            scoring_seconds=None,
            summary=None,
            summary_sources=[],
            summary_seconds=None,
        )
        if not articles:
            return response

        model_name = self._settings.embeddings_model
        embedder = self._embedder_provider(model_name)
        candidates = (
            await asyncio.to_thread(
                preselect,
                embedder,
                model_name,
                [request.keyword],
                articles,
                config.candidates_per_keyword,
            )
        )[request.keyword]

        provider = self._provider_factory(config)
        try:
            start = perf_counter()
            scores = await asyncio.to_thread(
                score_with_ai,
                provider,
                request.keyword,
                candidates,
                config.section_match_floor,
            )
            response.scoring_seconds = _elapsed(start)
            response.unscored = sum(1 for score in scores.values() if score is None)
            # Los que quedaron sin puntaje van al final.
            ranked = sorted(
                candidates,
                key=lambda candidate: (
                    _score_or_minus_one(scores[candidate.article.id]),
                    candidate.semantic_score,
                ),
                reverse=True,
            )
            response.candidates = [
                AITestCandidate(
                    article_id=candidate.article.id,
                    title=candidate.article.title,
                    source_name=candidate.article.source_name,
                    url=candidate.article.url,
                    semantic_score=candidate.semantic_score,
                    literal_match=candidate.literal_match,
                    section_match=candidate.section_match,
                    ai_score=scores[candidate.article.id],
                )
                for candidate in ranked
            ]

            chosen = [
                candidate.article
                for candidate in ranked
                if _score_or_minus_one(scores[candidate.article.id]) >= request.threshold
            ][: config.articles_per_summary]
            if request.summarize and chosen:
                contents = await self._contents.fetch(edition, chosen)
                items = [
                    SummaryItem(
                        title=article.title,
                        source_name=article.source_name,
                        text=contents[article.id].text,
                    )
                    for article in chosen
                ]
                start = perf_counter()
                response.summary = await asyncio.to_thread(
                    summarize, provider, request.keyword, items, config.max_chars_per_article
                )
                response.summary_seconds = _elapsed(start)
                response.summary_sources = [
                    AITestSource(
                        title=article.title,
                        url=article.url,
                        method=contents[article.id].method,
                        partial=contents[article.id].partial,
                        chars=len(contents[article.id].text),
                    )
                    for article in chosen
                ]
        finally:
            provider.close()
        return response
