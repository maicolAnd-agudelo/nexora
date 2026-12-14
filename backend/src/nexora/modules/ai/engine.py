"""Piezas del modo IA: preselección local, score con IA y resumen.

Funciones puras sobre sus entradas: las usan la prueba (/ai/test) y el procesamiento
diario. Las llamadas a la IA son bloqueantes: usarlas con asyncio.to_thread.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from nexora.infrastructure.ai import AIProvider
from nexora.infrastructure.embeddings import BaseEmbedder, cosine_similarities, get_profile
from nexora.modules.ai.prompts import (
    SCORE_SCHEMA,
    SCORING_SYSTEM,
    SUMMARY_SYSTEM,
    SummaryItem,
    clean_summary,
    parse_scores,
    scoring_prompt,
    summary_prompt,
)
from nexora.modules.articles.models import Article
from nexora.modules.matching.text import article_text, contains_keyword


@dataclass(frozen=True, slots=True)
class Candidate:
    article: Article
    semantic_score: float
    literal_match: bool


def preselect(
    embedder: BaseEmbedder,
    model_name: str,
    keywords: Sequence[str],
    articles: Sequence[Article],
    limit: int,
) -> dict[str, list[Candidate]]:
    """Por palabra clave: los `limit` titulares más parecidos, más los que la mencionan.

    Filtro barato con el modelo local para que la IA solo juzgue candidatos probables.
    Ordenados de más a menos parecido.
    """
    if not articles or not keywords:
        return {keyword: [] for keyword in keywords}

    profile = get_profile(model_name)
    texts = [article_text(article.title, article.description) for article in articles]
    passages = embedder.embed_passages(texts)
    queries = embedder.embed_queries(list(keywords))

    result: dict[str, list[Candidate]] = {}
    for keyword, query in zip(keywords, queries, strict=True):
        similarities = cosine_similarities(query, passages)
        ranked = np.argsort(-similarities)
        chosen = [int(index) for index in ranked[:limit]]
        chosen += [
            index
            for index, text in enumerate(texts)
            if index not in chosen and contains_keyword(keyword, text)
        ]
        result[keyword] = sorted(
            (
                Candidate(
                    article=articles[index],
                    semantic_score=profile.to_score(float(similarities[index])),
                    literal_match=contains_keyword(keyword, texts[index]),
                )
                for index in chosen
            ),
            key=lambda candidate: candidate.semantic_score,
            reverse=True,
        )
    return result


def score_with_ai(
    provider: AIProvider, keyword: str, candidates: Sequence[Candidate]
) -> dict[str, int]:
    """Score de 0 a 100 por id de titular. Los que la IA no puntúe quedan en 0."""
    if not candidates:
        return {}
    prompt = scoring_prompt(
        keyword,
        [(candidate.article.title, candidate.article.description) for candidate in candidates],
    )
    scores = parse_scores(
        provider.generate_json(SCORING_SYSTEM, prompt, SCORE_SCHEMA), len(candidates)
    )
    return {
        candidate.article.id: scores.get(number, 0)
        for number, candidate in enumerate(candidates, start=1)
    }


def summarize(
    provider: AIProvider, keyword: str, items: Sequence[SummaryItem], max_chars_per_item: int
) -> str:
    prompt = summary_prompt(keyword, items, max_chars_per_item)
    return clean_summary(provider.generate_text(SUMMARY_SYSTEM, prompt))
