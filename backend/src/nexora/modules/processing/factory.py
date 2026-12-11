"""Construcción de los servicios sin FastAPI.

El worker no pasa por la inyección de dependencias de FastAPI, así que arma los servicios
aquí. Llama a las mismas funciones `get_*` de cada módulo para no duplicar cómo se construyen.
"""

from nexora.core.config import Settings
from nexora.infrastructure.email import EmailSender
from nexora.infrastructure.embeddings import EmbedderProvider, load_embedder
from nexora.infrastructure.feeds import FeedReader
from nexora.infrastructure.persistence import BaseStorage
from nexora.modules.articles.repository import ArticleRepository
from nexora.modules.deliveries.dependencies import get_delivery_service, get_email_sender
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
    deliveries: DeliveryService,
) -> ProcessingService:
    return ProcessingService(
        collection=collection,
        matching=matching,
        deliveries=deliveries,
        runs=ProcessingRunRepository(storage),
        articles=ArticleRepository(storage),
        matching_results=MatchingRepository(storage),
        delivery_records=DeliveryRepository(storage),
        settings=settings,
    )


def build_processing_service(
    storage: BaseStorage,
    settings: Settings,
    reader: FeedReader,
    embedder_provider: EmbedderProvider = load_embedder,
    sender: EmailSender | None = None,
) -> ProcessingService:
    return create_processing_service(
        storage,
        settings,
        collection=get_collection_service(storage=storage, reader=reader, settings=settings),
        matching=get_matching_service(
            storage=storage, settings=settings, embedder_provider=embedder_provider
        ),
        deliveries=get_delivery_service(
            storage=storage, settings=settings, sender=sender or get_email_sender(settings)
        ),
    )
