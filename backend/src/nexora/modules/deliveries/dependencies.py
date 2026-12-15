"""Dependencias de FastAPI del módulo de envíos."""

from typing import Annotated

from fastapi import Depends

from nexora.core.config import Settings, get_settings
from nexora.infrastructure.email import EmailSender, SmtpEmailSender
from nexora.infrastructure.persistence import BaseStorage, get_storage
from nexora.modules.ai.repository import SummaryRepository
from nexora.modules.articles.repository import ArticleRepository
from nexora.modules.deliveries.alerts import AdminAlertService
from nexora.modules.deliveries.repository import DeliveryRepository
from nexora.modules.deliveries.service import DeliveryService
from nexora.modules.matching.repository import MatchingRepository
from nexora.modules.users.repository import UserRepository


def get_email_sender(settings: Annotated[Settings, Depends(get_settings)]) -> EmailSender:
    return SmtpEmailSender(settings)


def get_delivery_service(
    storage: Annotated[BaseStorage, Depends(get_storage)],
    settings: Annotated[Settings, Depends(get_settings)],
    sender: Annotated[EmailSender, Depends(get_email_sender)],
) -> DeliveryService:
    return DeliveryService(
        articles=ArticleRepository(storage),
        users=UserRepository(storage),
        matching=MatchingRepository(storage),
        deliveries=DeliveryRepository(storage),
        summaries=SummaryRepository(storage),
        settings=settings,
        sender=sender,
    )


def get_admin_alert_service(
    storage: Annotated[BaseStorage, Depends(get_storage)],
    sender: Annotated[EmailSender, Depends(get_email_sender)],
) -> AdminAlertService:
    return AdminAlertService(users=UserRepository(storage), sender=sender)


DeliveryServiceDep = Annotated[DeliveryService, Depends(get_delivery_service)]
AdminAlertServiceDep = Annotated[AdminAlertService, Depends(get_admin_alert_service)]
