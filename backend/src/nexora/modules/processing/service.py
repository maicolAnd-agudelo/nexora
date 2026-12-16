"""Procesamiento de una edición: recolección final, matching, IA, correo y limpieza."""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import date, datetime, timedelta

from nexora.core.clock import utc_now
from nexora.core.config import Settings
from nexora.core.editions import current_edition
from nexora.core.locks import TaskName, task_lock
from nexora.modules.ai.matching import AIMatchingService
from nexora.modules.ai.repository import SummaryRepository
from nexora.modules.articles.repository import ArticleRepository
from nexora.modules.contents.repository import ArticleContentRepository
from nexora.modules.deliveries.alerts import AdminAlertService
from nexora.modules.deliveries.repository import DeliveryRepository
from nexora.modules.deliveries.service import DeliveryService
from nexora.modules.matching.repository import MatchingRepository
from nexora.modules.matching.service import MatchingService
from nexora.modules.processing.models import (
    ProcessingRun,
    ProcessingStatus,
    ProcessingTrigger,
    StepName,
    StepStatus,
)
from nexora.modules.processing.repository import ProcessingRunRepository
from nexora.modules.processing.schedule import (
    collection_trigger,
    next_fire_times,
    processing_trigger,
)
from nexora.modules.processing.schemas import ProcessingSchedule
from nexora.modules.scraping.models import FeedStatus, ScrapingRun
from nexora.modules.scraping.service import CollectionService

log = logging.getLogger(__name__)

type StepAction = Callable[[], Awaitable[dict[str, int]]]

FINISHED = frozenset({ProcessingStatus.COMPLETED, ProcessingStatus.COMPLETED_WITH_ERRORS})
ALERT_STATUSES = frozenset({ProcessingStatus.FAILED, ProcessingStatus.COMPLETED_WITH_ERRORS})
PROCESSING_BUSY = "Ya hay un procesamiento en curso."
CLEANUP_BUSY = "Hay una recolección o un cálculo en curso y la limpieza no pudo esperar más."
CLEANUP_WAIT_SECONDS = 300
INTERRUPTED = "El procesamiento se interrumpió antes de terminar."


class StepFailedError(Exception):
    """Un paso falló: el procesamiento se detiene y los datos se conservan."""


def last_closed_edition(settings: Settings, now: datetime) -> date:
    """La edición que cerró más recientemente. A las 19:00 la actual ya es la de mañana."""
    return current_edition(settings, now) - timedelta(days=1)


def _failed_message(failed: int) -> str:
    return f"{failed} correo{'' if failed == 1 else 's'} no se pudo enviar."


class ProcessingService:
    def __init__(
        self,
        collection: CollectionService,
        matching: MatchingService,
        ai: AIMatchingService,
        deliveries: DeliveryService,
        alerts: AdminAlertService,
        runs: ProcessingRunRepository,
        articles: ArticleRepository,
        matching_results: MatchingRepository,
        contents: ArticleContentRepository,
        summaries: SummaryRepository,
        delivery_records: DeliveryRepository,
        settings: Settings,
        now: Callable[[], datetime] = utc_now,
    ) -> None:
        self._collection = collection
        self._matching = matching
        self._ai = ai
        self._deliveries = deliveries
        self._alerts = alerts
        self._runs = runs
        self._articles = articles
        self._matching_results = matching_results
        self._contents = contents
        self._summaries = summaries
        self._delivery_records = delivery_records
        self._settings = settings
        self._now = now

    # ------------------------------------------------------------------ consulta

    def closed_edition(self) -> date:
        return last_closed_edition(self._settings, self._now())

    def list_runs(self, edition: date | None = None, limit: int = 20) -> list[ProcessingRun]:
        return self._runs.list_recent(limit, edition)

    def schedule(self) -> ProcessingSchedule:
        now = self._now().astimezone(self._settings.timezone)
        return ProcessingSchedule(
            timezone=self._settings.app_timezone,
            collection_cron=self._settings.collection_cron,
            processing_hour=self._settings.processing_hour,
            current_edition=current_edition(self._settings, now),
            closed_edition=last_closed_edition(self._settings, now),
            next_collections=next_fire_times(collection_trigger(self._settings), now, 3),
            next_processing=next_fire_times(processing_trigger(self._settings), now, 1)[0],
            pending_retries=len(self._runs.list_by_status(ProcessingStatus.RETRYING)),
        )

    # --------------------------------------------------------------- recolección

    async def collect_current(self) -> ScrapingRun:
        return await self._collection.collect_current_edition()

    # ------------------------------------------------------------- procesamiento

    async def process_closed_edition(self, trigger: ProcessingTrigger) -> ProcessingRun | None:
        """Procesa la última edición cerrada, salvo que ya esté terminada o en reintentos.

        Sirve tanto para el horario de las 19:00 como para la recuperación al arrancar.
        Los ensayos no cuentan: una edición ensayada se sigue procesando de verdad.
        """
        edition = self.closed_edition()
        latest = self._latest_real_run(edition)
        if latest is not None and (
            latest.status in FINISHED or latest.status == ProcessingStatus.RETRYING
        ):
            return None
        return await self.process(edition, trigger)

    async def process(
        self, edition: date, trigger: ProcessingTrigger, dry_run: bool = False
    ) -> ProcessingRun:
        with task_lock(self._settings, TaskName.PROCESSING, PROCESSING_BUSY):
            self._close_interrupted()
            run = ProcessingRun(
                edition=edition, trigger=trigger, dry_run=dry_run, started_at=self._now()
            )
            self._runs.add(run)
            log.info(
                "Procesando la edición %s (%s%s).",
                edition,
                trigger,
                ", ensayo" if dry_run else "",
            )

            try:
                await self._run_step(run, StepName.COLLECTION, lambda: self._collect(edition))
                await self._run_step(run, StepName.MATCHING, lambda: self._match(edition))
                await self._run_ai_step(run, edition)
                if dry_run:
                    await self._run_step(run, StepName.DELIVERY, lambda: self._plan(edition))
                    await self._finish(run, with_errors=False)
                else:
                    delivery = await self._run_step(
                        run, StepName.DELIVERY, lambda: self._deliver(edition)
                    )
                    run.delivery_attempts = 1
                    await self._after_delivery(run, delivery["failed"])
            except StepFailedError as exc:
                self._fail(run, str(exc))
            await self._alert(run)
            return run

    # ---------------------------------------------------------------- reintentos

    async def retry_pending(self) -> list[ProcessingRun]:
        """Reintenta los correos fallidos de los procesamientos cuyo reintento ya venció."""
        if not self._due_retries():
            return []
        with task_lock(self._settings, TaskName.PROCESSING, PROCESSING_BUSY):
            due = self._due_retries()  # Se vuelve a leer ya con el bloqueo tomado.
            for run in due:
                await self._retry(run)
        return due

    def _due_retries(self) -> list[ProcessingRun]:
        now = self._now()
        return [
            run
            for run in self._runs.list_by_status(ProcessingStatus.RETRYING)
            if run.next_retry_at is None or run.next_retry_at <= now
        ]

    async def _retry(self, run: ProcessingRun) -> None:
        step = run.step(StepName.DELIVERY)
        try:
            # Sin force: solo se reenvían los correos que no quedaron enviados.
            result = await asyncio.to_thread(self._deliveries.send_edition, run.edition)
            failed = result.failed
            step.summary["sent"] = step.summary.get("sent", 0) + result.sent
            step.summary["failed"] = failed
        except Exception as exc:
            log.warning("El reintento de la edición %s falló: %s", run.edition, exc)
            failed = step.summary.get("failed", 1)

        run.delivery_attempts += 1
        step.finished_at = self._now()
        log.info(
            "Reintento %d de la edición %s: %d correos pendientes.",
            run.delivery_attempts - 1,
            run.edition,
            failed,
        )
        try:
            await self._after_delivery(run, failed)
        except StepFailedError as exc:
            self._fail(run, str(exc))
        await self._alert(run)

    # ------------------------------------------------------------------- pasos

    async def _run_step(
        self, run: ProcessingRun, name: StepName, action: StepAction
    ) -> dict[str, int]:
        step = run.step(name)
        step.status = StepStatus.RUNNING
        step.started_at = self._now()
        self._runs.update(run)
        try:
            summary = await action()
        except Exception as exc:
            step.status = StepStatus.FAILED
            step.error = str(exc) or exc.__class__.__name__
            step.finished_at = self._now()
            raise StepFailedError(f"Falló el paso '{name}': {step.error}") from exc

        step.status = StepStatus.SUCCESS
        step.summary = summary
        step.finished_at = self._now()
        self._runs.update(run)
        return summary

    async def _run_ai_step(self, run: ProcessingRun, edition: date) -> None:
        """Modo IA. Si tuvo que usar el respaldo, el paso queda parcial con el motivo."""
        errors: list[str] = []

        async def action() -> dict[str, int]:
            result = await self._ai.run(edition)
            errors.extend(result.errors)
            return result.summary()

        await self._run_step(run, StepName.AI, action)
        if errors:
            step = run.step(StepName.AI)
            step.status, step.error = StepStatus.PARTIAL, " ".join(errors)
            self._runs.update(run)
            log.warning("Edición %s: modo IA con respaldo. %s", run.edition, step.error)

    async def _collect(self, edition: date) -> dict[str, int]:
        scraping = await self._collection.collect(edition)
        # Si todos los feeds fallan se sigue con lo recolectado durante el día.
        return {
            "feeds": len(scraping.feeds),
            "feeds_failed": sum(feed.status == FeedStatus.ERROR for feed in scraping.feeds),
            "new_articles": sum(feed.new for feed in scraping.feeds),
            "articles": len(self._articles.list_by_edition(edition)),
        }

    async def _match(self, edition: date) -> dict[str, int]:
        result = await asyncio.to_thread(self._matching.run_semantic, edition)
        return {"articles": result.articles, "keywords": result.keywords, "matches": result.matches}

    async def _deliver(self, edition: date) -> dict[str, int]:
        result = await asyncio.to_thread(self._deliveries.send_edition, edition)
        return {
            "sent": result.sent,
            "failed": result.failed,
            "skipped": result.skipped,
            "already_sent": result.already_sent,
        }

    async def _plan(self, edition: date) -> dict[str, int]:
        plan = await asyncio.to_thread(self._deliveries.plan_edition, edition)
        return {
            "would_send": plan.would_send,
            "skipped": plan.skipped,
            "already_sent": plan.already_sent,
        }

    async def _after_delivery(self, run: ProcessingRun, failed: int) -> None:
        """Decide si se termina el procesamiento o se programa otro reintento."""
        step = run.step(StepName.DELIVERY)
        if failed == 0:
            step.status, step.error = StepStatus.SUCCESS, None
            await self._finish(run, with_errors=False)
            return

        step.status, step.error = StepStatus.PARTIAL, _failed_message(failed)
        retries_done = run.delivery_attempts - 1
        if retries_done >= self._settings.delivery_max_retries:
            await self._finish(run, with_errors=True)
            return

        run.status = ProcessingStatus.RETRYING
        run.next_retry_at = self._now() + timedelta(
            minutes=self._settings.delivery_retry_interval_minutes
        )
        self._runs.update(run)
        log.warning(
            "Edición %s: %s Próximo reintento: %s.", run.edition, step.error, run.next_retry_at
        )

    async def _finish(self, run: ProcessingRun, with_errors: bool) -> None:
        ai_step = run.find_step(StepName.AI)
        if ai_step is not None and ai_step.status == StepStatus.PARTIAL:
            with_errors = True
        if run.dry_run:
            run.step(StepName.CLEANUP).status = StepStatus.SKIPPED
        else:
            await self._run_step(
                run, StepName.CLEANUP, lambda: asyncio.to_thread(self._cleanup, run.edition)
            )

        run.status = (
            ProcessingStatus.COMPLETED_WITH_ERRORS if with_errors else ProcessingStatus.COMPLETED
        )
        run.next_retry_at = None
        run.finished_at = self._now()
        self._runs.update(run)
        log.info("Edición %s: %s.", run.edition, run.status)
        self._prune()

    def _cleanup(self, edition: date) -> dict[str, int]:
        # Espera a que termine cualquier recolección o matching: si escribieran al mismo
        # tiempo, podrían volver a guardar los registros recién borrados.
        with (
            task_lock(self._settings, TaskName.COLLECTION, CLEANUP_BUSY, CLEANUP_WAIT_SECONDS),
            task_lock(self._settings, TaskName.MATCHING, CLEANUP_BUSY, CLEANUP_WAIT_SECONDS),
        ):
            articles = self._articles.delete_edition(edition)
            scores, matches = self._matching_results.delete_edition(edition)
            contents = self._contents.delete_edition(edition)
            summaries = self._summaries.delete_edition(edition)
        return {
            "articles": articles,
            "keyword_scores": scores,
            "matches": matches,
            "article_contents": contents,
            "summaries": summaries,
        }

    # ------------------------------------------------------------------- alertas

    async def _alert(self, run: ProcessingRun) -> None:
        """Avisa a los administradores si un procesamiento real terminó mal.

        Nunca falla: un error al avisar queda en el log y no cambia el resultado.
        """
        if run.dry_run or run.status not in ALERT_STATUSES:
            return
        await asyncio.to_thread(self._alerts.notify, run)

    # ------------------------------------------------------------------ estados

    def _latest_real_run(self, edition: date) -> ProcessingRun | None:
        runs = [run for run in self._runs.list_by_edition(edition) if not run.dry_run]
        return max(runs, key=lambda run: run.started_at, default=None)

    def _fail(self, run: ProcessingRun, error: str) -> None:
        for step in run.steps:
            if step.status in (StepStatus.PENDING, StepStatus.RUNNING):
                step.status = StepStatus.SKIPPED
        run.status = ProcessingStatus.FAILED
        run.error = error
        run.next_retry_at = None
        run.finished_at = self._now()
        self._runs.update(run)
        log.error("Edición %s: %s", run.edition, error)

    def _close_interrupted(self) -> None:
        """Marca como fallidos los procesamientos que quedaron 'running' tras un corte.

        Se llama con el bloqueo tomado: ningún otro procesamiento puede estar vivo.
        """
        for run in self._runs.list_by_status(ProcessingStatus.RUNNING):
            for step in run.steps:
                if step.status == StepStatus.RUNNING:
                    step.status, step.error = StepStatus.FAILED, INTERRUPTED
                elif step.status == StepStatus.PENDING:
                    step.status = StepStatus.SKIPPED
            run.status = ProcessingStatus.FAILED
            run.error = INTERRUPTED
            run.finished_at = self._now()
            self._runs.update(run)

    def _prune(self) -> None:
        reference = current_edition(self._settings, self._now())
        runs = self._runs.prune(
            before=reference - timedelta(days=self._settings.processing_runs_retention_days)
        )
        deliveries = self._delivery_records.prune(
            before=reference - timedelta(days=self._settings.deliveries_retention_days)
        )
        if runs or deliveries:
            log.info("Retención: %d procesamientos y %d envíos borrados.", runs, deliveries)
