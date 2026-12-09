"""Similitud coseno entre vectores."""

import numpy as np

_EPSILON = 1e-12


def cosine_similarities(query: np.ndarray, passages: np.ndarray) -> np.ndarray:
    """Similitud coseno entre un vector y cada fila de una matriz. Valores entre -1 y 1."""
    if passages.size == 0:
        return np.empty(0, dtype=np.float32)

    query_unit = query / max(float(np.linalg.norm(query)), _EPSILON)
    norms = np.linalg.norm(passages, axis=1)
    norms[norms < _EPSILON] = _EPSILON
    return (passages / norms[:, None]) @ query_unit
