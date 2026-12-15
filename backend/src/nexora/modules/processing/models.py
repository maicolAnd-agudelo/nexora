"""Registro del procesamiento de cada edición."""

from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, Field

from nexora.core.ids import new_id


class ProcessingTrigger(StrEnum):
    SCHEDULED = "scheduled"  # Lo lanzó el programador o el cron.
    MANUAL = "manual"  # Lo lanzó un administrador desde la API.
    RECOVERY = "recovery"  # El worker arrancó y encontró la edición pendiente.


class ProcessingStatus(StrEnum):
    RUNNING = "running"
    RETRYING = "retrying"  # Algunos correos fallaron: hay reintentos pendientes.
    COMPLETED = "completed"
    # Se agotaron los reintentos de correo, o el modo IA tuvo que usar el respaldo.
    COMPLETED_WITH_ERRORS = "completed_with_errors"
    FAILED = "failed"  # Un paso falló: no se envió o no se limpió; los datos se conservan.


class StepName(StrEnum):
    COLLECTION = "collection"
    MATCHING = "matching"
    AI = "ai"
    DELIVERY = "delivery"
    CLEANUP = "cleanup"


class StepStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    # Correo: algunos envíos fallaron. IA: se usó el respaldo semántico o faltan resúmenes.
    PARTIAL = "partial"
    FAILED = "failed"
    SKIPPED = "skipped"


class ProcessingStep(BaseModel):
    name: StepName
    status: StepStatus = StepStatus.PENDING
    started_at: datetime | None = None
    finished_at: datetime | None = None
    summary: dict[str, int] = Field(default_factory=dict)
    error: str | None = None


def _all_steps() -> list[ProcessingStep]:
    return [ProcessingStep(name=name) for name in StepName]


class ProcessingRun(BaseModel):
    id: str = Field(default_factory=new_id)
    edition: date
    trigger: ProcessingTrigger
    status: ProcessingStatus = ProcessingStatus.RUNNING
    # Ensayo: recolecta y calcula, pero no envía correos ni borra datos.
    # No cuenta como procesamiento de la edición: no bloquea el real ni la recuperación.
    dry_run: bool = False
    steps: list[ProcessingStep] = Field(default_factory=_all_steps)
    delivery_attempts: int = 0
    next_retry_at: datetime | None = None
    started_at: datetime
    finished_at: datetime | None = None
    error: str | None = None

    def step(self, name: StepName) -> ProcessingStep:
        """El paso indicado. Los registros anteriores al paso IA lo reciben al pedirlo."""
        found = self.find_step(name)
        if found is None:
            found = ProcessingStep(name=name, status=StepStatus.SKIPPED)
            self.steps.append(found)
            self.steps.sort(key=lambda step: list(StepName).index(step.name))
        return found

    def find_step(self, name: StepName) -> ProcessingStep | None:
        return next((step for step in self.steps if step.name == name), None)
