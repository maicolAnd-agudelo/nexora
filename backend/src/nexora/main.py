"""Punto de entrada de la API de Nexora."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime

import uvicorn
from fastapi import Depends, FastAPI

from nexora import __version__
from nexora.core.config import get_settings
from nexora.core.error_handlers import register_error_handlers
from nexora.infrastructure.persistence import get_storage
from nexora.modules.ai.router import router as ai_router
from nexora.modules.articles.router import router as articles_router
from nexora.modules.auth.dependencies import require_admin
from nexora.modules.auth.router import router as auth_router
from nexora.modules.contents.router import router as contents_router
from nexora.modules.deliveries.router import router as deliveries_router
from nexora.modules.matching.router import router as matching_router
from nexora.modules.processing.router import router as processing_router
from nexora.modules.scraping.router import router as scraping_router
from nexora.modules.sources.router import router as sources_router
from nexora.modules.users.bootstrap import bootstrap_initial_admin
from nexora.modules.users.router import router as users_router

# Routers que exigen un administrador con sesión. Un router nuevo se agrega aquí y
# queda protegido: no hay forma de dejar un endpoint abierto por olvido.
PROTECTED_ROUTERS = (
    users_router,
    sources_router,
    contents_router,
    scraping_router,
    articles_router,
    matching_router,
    ai_router,
    deliveries_router,
    processing_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    storage = get_storage()
    # Crea los archivos de datos que falten y valida los existentes.
    # Si alguno está corrupto, la aplicación no arranca.
    storage.initialize()
    bootstrap_initial_admin(storage, get_settings())
    yield


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        lifespan=lifespan,
    )

    register_error_handlers(app)

    # Públicos: /health y /auth/login (el resto de /auth exige sesión por sí mismo).
    app.include_router(auth_router)
    for router in PROTECTED_ROUTERS:
        app.include_router(router, dependencies=[Depends(require_admin)])

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {
            "status": "ok",
            "version": __version__,
            "environment": settings.app_env,
            "timezone": settings.app_timezone,
            "server_time": datetime.now(settings.timezone).isoformat(),
        }

    return app


app = create_app()


def run() -> None:
    settings = get_settings()
    uvicorn.run(
        "nexora.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.is_development,
    )
