"""Construcción de los servicios sin FastAPI.

El worker no pasa por la inyección de dependencias de FastAPI, así que arma los servicios
aquí. Llama a las mismas funciones `get_*` de cada módulo para no duplicar cómo se construyen.
"""

import httpx2

from nexora.core.config import Settings
from nexora.infrastructure.email import EmailSender
from nexora.infrastructure.embeddings import EmbedderProvider, load_embedder
from nexora.infrastructure.feeds import FeedReader
from nexora.infrastructure.persistence import BaseStorage
from nexora.modules.ai.dependencies import create_ai_matching_service
from nexora.modules.ai.matching import AIMatchingService
from nexora.modules.ai.provider import ProviderFactory, build_provider
from nexora.modules.ai.repository import SummaryRepository
from nexora.modules.articles.repository import ArticleRepository
from nexora.modules.contents.dependencies import get_content_service
from nexora.modules.contents.repository import ArticleContentRepository
from nexora.modules.deliveries.alerts import AdminAlertService
from nexora.modules.deliveries.dependencies import (
    get_admin_alert_service,
    get_delivery_service,
    get_email_sender,
)
from nexora.modules.deliveries.repository import DeliveryRepository
from nexora.modules.deliveries.service import DeliveryService
from nexora.modules.matching.dependencies import get_matching_service
from nexora.modules.matching.repository import MatchingRepository
from nexora.modules.matching.service import MatchingService
from nexora.modules.processing.repository import ProcessingRunRepository
from nexora.modules.processing.service import ProcessingService
from nexora.modules.scraping.dependencies import get_collection_service
from nexora.modules.scraping.service import CollectionService


def create_processing_service(
    storage: BaseStorage,
    settings: Settings,
    collection: CollectionService,
    matching: MatchingService,
    ai: AIMatchingService,
    deliveries: DeliveryService,
    alerts: AdminAlertService,
) -> ProcessingService:
    return ProcessingService(
        collection=collection,
        matching=matching,
        ai=ai,
        deliveries=deliveries,
        alerts=alerts,
        runs=ProcessingRunRepository(storage),
        articles=ArticleRepository(storage),
        matching_results=MatchingRepository(storage),
        contents=ArticleContentRepository(storage),
        summaries=SummaryRepository(storage),
        delivery_records=DeliveryRepository(storage),
        settings=settings,
    )


def build_processing_service(
    storage: BaseStorage,
    settings: Settings,
    reader: FeedReader,
    client: httpx2.AsyncClient | None = None,
    embedder_provider: EmbedderProvider = load_embedder,
    sender: EmailSender | None = None,
    provider_factory: ProviderFactory = build_provider,
) -> ProcessingService:
    """`client` descarga el texto completo de las noticias en el modo IA.

    El worker pasa el mismo cliente de la recolección, que abre y cierra él. Sin cliente
    se usa uno simple: solo se abre si hay usuarios en modo IA (por ejemplo, en pruebas).
    """
    sender = sender or get_email_sender(settings)
    contents = get_content_service(
        storage=storage, settings=settings, client=client or httpx2.AsyncClient()
    )
    return create_processing_service(
        storage,
        settings,
        collection=get_collection_service(storage=storage, reader=reader, settings=settings),
        matching=get_matching_service(
            storage=storage, settings=settings, embedder_provider=embedder_provider
        ),
        ai=create_ai_matching_service(
            storage, settings, contents, embedder_provider, provider_factory
        ),
        deliveries=get_delivery_service(storage=storage, settings=settings, sender=sender),
        alerts=get_admin_alert_service(storage=storage, sender=sender),
    )
