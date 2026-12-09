"""Pruebas de normalización y coincidencia literal."""

from nexora.modules.matching.text import article_text, contains_keyword, normalize_text


def test_normalize_removes_accents_case_and_extra_spaces() -> None:
    assert normalize_text("  Fútbol   ÁRBITRO ") == "futbol arbitro"


def test_keyword_matches_ignoring_case_and_accents() -> None:
    assert contains_keyword("futbol", "Fútbol colombiano en racha")
    assert contains_keyword("Fútbol", "el futbol colombiano")


def test_keyword_must_be_a_whole_word() -> None:
    assert contains_keyword("tenis", "Final de Tenis en París")
    assert not contains_keyword("tenis", "El tenista colombiano avanza")


def test_multiword_keyword_matches() -> None:
    assert contains_keyword("inteligencia artificial", "La Inteligencia  Artificial llega")


def test_keyword_next_to_punctuation_matches() -> None:
    assert contains_keyword("petro", "Gobierno de Petro, en el centro del debate")


def test_article_text_joins_title_and_description() -> None:
    assert article_text("Título", "Resumen") == "Título. Resumen"
    assert article_text("Título", None) == "Título"
