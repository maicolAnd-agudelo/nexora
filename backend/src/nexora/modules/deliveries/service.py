"""Envío del correo diario a los suscriptores."""

from collections.abc import Callable
from datetime import date, datetime

from nexora.core.clock import utc_now
from nexora.core.config import Settings
from nexora.core.editions import current_edition
from nexora.core.exceptions import NotFoundError, ValidationFailedError
from nexora.core.locks import TaskName, task_lock
from nexora.infrastructure.email import EmailSender, EmailSendError, OutgoingEmail
from nexora.modules.ai.models import KeywordSummary
from nexora.modules.ai.repository import SummaryRepository
from nexora.modules.articles.models import Article
from nexora.modules.articles.repository import ArticleRepository
from nexora.modules.deliveries.digest import Digest, build_digest
from nexora.modules.deliveries.models import Delivery, DeliveryStatus
from nexora.modules.deliveries.renderer import RenderedEmail, render_digest
from nexora.modules.deliveries.repository import DeliveryRepository
from nexora.modules.deliveries.schemas import (
    DeliveryPlan,
    DeliveryRunResult,
    EmailTestRequest,
    EmailTestResult,
)
from nexora.modules.matching.repository import MatchingRepository
from nexora.modules.users.models import User
from nexora.modules.users.repository import UserRepository

TEST_PREFIX = "[Prueba] "
DELIVERY_BUSY = "Ya hay un envío de correos en curso."


class DeliveryService:
    """Sus métodos bloquean (SMTP): llamarlos fuera del hilo de eventos."""

    def __init__(
        self,
        articles: ArticleRepository,
        users: UserRepository,
        matching: MatchingRepository,
        deliveries: DeliveryRepository,
        summaries: SummaryRepository,
        settings: Settings,
        sender: EmailSender,
        now: Callable[[], datetime] = utc_now,
    ) -> None:
        self._articles = articles
        self._users = users
        self._matching = matching
        self._deliveries = deliveries
        self._summaries = summaries
        self._settings = settings
        self._sender = sender
        self._now = now

    # ------------------------------------------------------------------ consulta

    def list_deliveries(self, edition: date | None = None) -> list[Delivery]:
        deliveries = self._deliveries.list_by_edition(edition or self._edition())
        return sorted(deliveries, key=lambda delivery: delivery.email)

    def preview(self, user_id: str, edition: date | None = None) -> RenderedEmail:
        user = self._get_subscriber(user_id)
        return render_digest(self._digest_for(user, edition or self._edition()))

    # -------------------------------------------------------------------- prueba

    def send_test(self, request: EmailTestRequest) -> EmailTestResult:
        """Envía un correo de prueba. No queda en el registro de envíos."""
        if request.user_id is None:
            email = OutgoingEmail(
                to_address=request.to,
                to_name="",
                subject=f"{TEST_PREFIX}Nexora: configuración de correo",
                text="Si lees esto, Nexora puede enviar correos con la configuración actual.",
                html=(
                    "<p>Si lees esto, <strong>Nexora puede enviar correos</strong> "
                    "con la configuración actual.</p>"
                ),
            )
        else:
            user = self._get_subscriber(request.user_id)
            rendered = render_digest(self._digest_for(user, request.edition or self._edition()))
            email = OutgoingEmail(
                to_address=request.to,
                to_name=user.name,
                subject=TEST_PREFIX + rendered.subject,
                text=rendered.text,
                html=rendered.html,
            )

        self._sender.send(email)  # EmailSendError sube al router: 502.
        return EmailTestResult(to=request.to, subject=email.subject)

    # -------------------------------------------------------------------- ensayo

    def plan_edition(self, edition: date | None = None) -> DeliveryPlan:
        """Ensayo: calcula qué correos se enviarían, sin enviar ni registrar nada.

        Arma cada correo con la plantilla, así un error en ella también aparece en el ensayo.
        """
        target = edition or self._edition()
        sent_before = {
            delivery.user_id
            for delivery in self._deliveries.list_by_edition(target)
            if delivery.status == DeliveryStatus.SENT
        }
        articles = {article.id: article for article in self._articles.list_by_edition(target)}
        summaries = self._summaries_of(target)
        would_send = skipped = already_sent = 0

        for user in self._users.list_all():
            if not user.enabled or user.subscription is None:
                continue
            if user.id in sent_before:
                already_sent += 1
            else:
                render_digest(self._digest_for(user, target, articles, summaries))
                would_send += 1

        return DeliveryPlan(
            edition=target, would_send=would_send, skipped=skipped, already_sent=already_sent
        )

    # --------------------------------------------------------------------- envío

    def send_edition(self, edition: date | None = None, force: bool = False) -> DeliveryRunResult:
        """Envía a todos los usuarios activos con suscripción, administradores incluidos.

        Usa las coincidencias ya calculadas: el matching se ejecuta antes.
        Un solo envío a la vez entre todos los procesos (API, worker y cron).
        """
        with task_lock(self._settings, TaskName.DELIVERY, DELIVERY_BUSY):
            return self._send_edition(edition or self._edition(), force)

    def _send_edition(self, edition: date, force: bool) -> DeliveryRunResult:
        previous = {
            delivery.user_id: delivery for delivery in self._deliveries.list_by_edition(edition)
        }
        articles = {article.id: article for article in self._articles.list_by_edition(edition)}
        summaries = self._summaries_of(edition)
        counts = dict.fromkeys(DeliveryStatus, 0)
        already_sent = 0
        deliveries: list[Delivery] = []

        for user in self._users.list_all():
            if not user.enabled or user.subscription is None:
                continue
            existing = previous.get(user.id)
            if existing is not None and existing.status == DeliveryStatus.SENT and not force:
                already_sent += 1
                deliveries.append(existing)
                continue
            delivery = self._deliver(user, edition, articles, summaries)
            counts[delivery.status] += 1
            deliveries.append(delivery)

        # Se conservan los registros de usuarios que ya no reciben (por ejemplo, pausados).
        merged = previous | {delivery.user_id: delivery for delivery in deliveries}
        self._deliveries.replace_edition(edition, list(merged.values()))

        return DeliveryRunResult(
            edition=edition,
            sent=counts[DeliveryStatus.SENT],
            failed=counts[DeliveryStatus.FAILED],
            skipped=counts[DeliveryStatus.SKIPPED],
            already_sent=already_sent,
            deliveries=sorted(deliveries, key=lambda delivery: delivery.email),
        )

    def _deliver(
        self,
        user: User,
        edition: date,
        articles: dict[str, Article],
        summaries: dict[str, KeywordSummary],
    ) -> Delivery:
        assert user.subscription is not None
        now = self._now()
        digest = self._digest_for(user, edition, articles, summaries)
        rendered = render_digest(digest)
        try:
            self._sender.send(
                OutgoingEmail(
                    to_address=user.email,
                    to_name=user.name,
                    subject=rendered.subject,
                    text=rendered.text,
                    html=rendered.html,
                )
            )
        except EmailSendError as exc:
            status, detail, sent_at = DeliveryStatus.FAILED, str(exc), None
        else:
            status, detail, sent_at = DeliveryStatus.SENT, None, self._now()

        return Delivery(
            edition=edition,
            user_id=user.id,
            email=user.email,
            status=status,
            articles=digest.total_articles,
            keywords_without_news=digest.keywords_without_news,
            detail=detail,
            created_at=now,
            sent_at=sent_at,
        )

    # ------------------------------------------------------------------ privados

    def _edition(self) -> date:
        return current_edition(self._settings, self._now())

    def _summaries_of(self, edition: date) -> dict[str, KeywordSummary]:
        return {summary.id: summary for summary in self._summaries.list_by_edition(edition)}

    def _digest_for(
        self,
        user: User,
        edition: date,
        articles: dict[str, Article] | None = None,
        summaries: dict[str, KeywordSummary] | None = None,
    ) -> Digest:
        assert user.subscription is not None
        if articles is None:
            articles = {article.id: article for article in self._articles.list_by_edition(edition)}
        if summaries is None:
            summaries = self._summaries_of(edition)
        matches = [
            match
            for match in self._matching.list_matches(edition, user.id)
            if match.mode == user.subscription.mode
        ]
        return build_digest(
            user,
            edition,
            matches,
            articles,
            self._settings.timezone,
            self._settings.email_max_items_per_keyword,
            summaries,
        )

    def _get_subscriber(self, user_id: str) -> User:
        user = next((user for user in self._users.list_all() if user.id == user_id), None)
        if user is None:
            raise NotFoundError(f"No existe el usuario {user_id}.")
        if user.subscription is None:
            raise ValidationFailedError("El usuario no tiene suscripción: no recibe correo.")
        return user
