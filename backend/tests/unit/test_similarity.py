"""Pruebas de la similitud coseno."""

import numpy as np
import pytest

from nexora.infrastructure.embeddings import cosine_similarities


def test_identical_and_orthogonal_vectors() -> None:
    query = np.array([1.0, 0.0])
    passages = np.array([[1.0, 0.0], [0.0, 1.0]])

    assert cosine_similarities(query, passages) == pytest.approx([1.0, 0.0])


def test_similarity_ignores_vector_length() -> None:
    query = np.array([1.0, 1.0])
    passages = np.array([[2.0, 2.0], [10.0, 10.0]])

    assert cosine_similarities(query, passages) == pytest.approx([1.0, 1.0])


def test_zero_vector_does_not_produce_nan() -> None:
    similarities = cosine_similarities(np.array([1.0, 0.0]), np.array([[0.0, 0.0]]))

    assert not np.isnan(similarities).any()


def test_empty_passages_return_empty_array() -> None:
    assert cosine_similarities(np.array([1.0]), np.empty((0, 0))).size == 0
