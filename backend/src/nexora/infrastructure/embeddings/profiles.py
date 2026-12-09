"""Modelos de embeddings soportados, con su calibración."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelProfile:
    """Configuración de un modelo.

    La similitud coseno de cada modelo tiene su propia escala. La calibración la
    convierte en un porcentaje comparable entre modelos:
      - similarity_floor: similitud típica de titulares sin relación (0 %).
      - similarity_ceiling: similitud de titulares claramente relacionados (100 %).
    Valores medidos con titulares reales de El Tiempo (edición 2026-12-09).
    """

    name: str
    similarity_floor: float
    similarity_ceiling: float
    # Algunos modelos (como la familia E5) esperan un prefijo distinto para
    # búsquedas y para documentos. Los actuales no lo necesitan.
    query_prefix: str = ""
    passage_prefix: str = ""

    def to_score(self, similarity: float) -> float:
        """Convierte una similitud coseno en un score de 0 a 100 (un decimal)."""
        span = self.similarity_ceiling - self.similarity_floor
        value = (similarity - self.similarity_floor) / span * 100
        return round(min(max(value, 0.0), 100.0), 1)


_PROFILES = (
    ModelProfile(
        "sentence-transformers/paraphrase-multilingual-mpnet-base-v2",
        similarity_floor=0.15,
        similarity_ceiling=0.50,
    ),
    ModelProfile(
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        similarity_floor=0.07,
        similarity_ceiling=0.45,
    ),
    ModelProfile(
        "jinaai/jina-embeddings-v2-base-es",
        similarity_floor=0.00,
        similarity_ceiling=0.30,
    ),
)

SUPPORTED_MODELS: dict[str, ModelProfile] = {profile.name: profile for profile in _PROFILES}


def get_profile(model_name: str) -> ModelProfile:
    try:
        return SUPPORTED_MODELS[model_name]
    except KeyError:
        supported = ", ".join(SUPPORTED_MODELS)
        raise ValueError(
            f"Modelo de embeddings no soportado: {model_name!r}. Opciones: {supported}."
        ) from None
