"""Pruebas del score con IA: reintento de ids omitidos y regla de sección."""

import re
from datetime import date
from typing import Any

from nexora.core.clock import utc_now
from nexora.modules.ai.engine import Candidate, in_sections, score_with_ai
from nexora.modules.articles.models import Article


class ScriptedProvider:
    """Da a cada titular el score indicado; los de `omit` no aparecen en la respuesta."""

    def __init__(self, scores: dict[str, int], omit: set[str] | None = None) -> None:
        self.scores = scores
        self.omit = omit or set()
        self.prompts: list[str] = []

    def generate_json(self, system: str, prompt: str, schema: dict[str, Any]) -> dict[str, Any]:
        self.prompts.append(prompt)
        result = []
        for number, line in re.findall(r"^\[(\d+)\] (.+)$", prompt, re.MULTILINE):
            title = next(title for title in self.scores if line.startswith(title))
            if title not in self.omit:
                result.append({"id": int(number), "score": self.scores[title]})
        return {"scores": result}


def candidate(title: str, sections: list[str], section_match: bool = False) -> Candidate:
    article = Article(
        id=title,
        edition=date(2026, 12, 14),
        url=f"https://medio.example.com/{len(title)}",
        title=title,
        description=None,
        published_at=utc_now(),
        source_id="medio",
        source_name="Medio",
        sections=sections,
        collected_at=utc_now(),
    )
    return Candidate(
        article=article, semantic_score=50.0, literal_match=False, section_match=section_match
    )


def test_keyword_in_sections_ignores_accents_and_case() -> None:
    assert in_sections("fútbol", ["Deportes", "Fútbol internacional"])
    assert in_sections("futbol", ["FÚTBOL COLOMBIANO"])
    assert not in_sections("fútbol", ["Deportes", "Ciclismo"])
    assert not in_sections("fútbol", [])


def test_section_floor_raises_low_scores_only() -> None:
    provider = ScriptedProvider({"Luis Díaz en Alemania": 0, "Final de la Liga": 95})
    candidates = [
        candidate("Luis Díaz en Alemania", ["Fútbol internacional"], section_match=True),
        candidate("Final de la Liga", ["Fútbol colombiano"], section_match=True),
    ]

    scores = score_with_ai(provider, "fútbol", candidates, section_floor=70)

    assert scores == {"Luis Díaz en Alemania": 70, "Final de la Liga": 95}


def test_section_floor_zero_disables_the_rule() -> None:
    provider = ScriptedProvider({"Luis Díaz en Alemania": 0})
    candidates = [candidate("Luis Díaz en Alemania", ["Fútbol internacional"], True)]

    assert score_with_ai(provider, "fútbol", candidates, section_floor=0) == {
        "Luis Díaz en Alemania": 0
    }


def test_section_floor_also_covers_headlines_the_model_skipped() -> None:
    provider = ScriptedProvider({"Luis Díaz en Alemania": 0}, omit={"Luis Díaz en Alemania"})
    candidates = [candidate("Luis Díaz en Alemania", ["Fútbol internacional"], True)]

    scores = score_with_ai(provider, "fútbol", candidates, section_floor=70)

    assert scores == {"Luis Díaz en Alemania": 70}
    assert len(provider.prompts) == 2  # Se pidió de nuevo antes de aplicar la regla.


def test_omitted_headlines_without_section_stay_unscored() -> None:
    provider = ScriptedProvider({"Sube el dólar": 5, "Final": 90}, omit={"Sube el dólar"})
    candidates = [candidate("Final", ["Deportes"]), candidate("Sube el dólar", ["Economía"])]

    scores = score_with_ai(provider, "fútbol", candidates, section_floor=70)

    assert scores == {"Final": 90, "Sube el dólar": None}
