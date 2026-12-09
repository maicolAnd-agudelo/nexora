"""Pruebas de la escala calibrada."""

from nexora.infrastructure.embeddings import ModelProfile

PROFILE = ModelProfile("prueba", similarity_floor=0.15, similarity_ceiling=0.50)


def test_floor_is_zero_and_ceiling_is_one_hundred() -> None:
    assert PROFILE.to_score(0.15) == 0.0
    assert PROFILE.to_score(0.50) == 100.0


def test_values_in_between_are_proportional() -> None:
    assert PROFILE.to_score(0.325) == 50.0


def test_values_outside_the_range_are_clamped() -> None:
    assert PROFILE.to_score(-0.2) == 0.0
    assert PROFILE.to_score(0.9) == 100.0
