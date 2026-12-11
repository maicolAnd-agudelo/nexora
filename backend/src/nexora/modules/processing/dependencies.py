"""Dependencias de FastAPI del módulo de procesamiento."""

from typing import Annotated

from fastapi import Depends

from nexora.core.config import Settings, get_settings
from nexora.infrastructure.persistence import BaseStorage, get_storage
from nexora.modules.deliveries.dependencies import DeliveryServiceDep
from nexora.modules.matching.dependencies import MatchingServiceDep
from nexora.modules.processing.factory import create_processing_service
from nexora.modules.processing.service import ProcessingService
from nexora.modules.scraping.dependencies import CollectionServiceDep


def get_processing_service(
    storage: Annotated[BaseStorage, Depends(get_storage)],
    settings: Annotated[Settings, Depends(get_settings)],
    collection: CollectionServiceDep,
    matching: MatchingServiceDep,
    deliveries: DeliveryServiceDep,
) -> ProcessingService:
    return create_processing_service(storage, settings, collection, matching, deliveries)


ProcessingServiceDep = Annotated[ProcessingService, Depends(get_processing_service)]
