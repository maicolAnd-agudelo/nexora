"""Traducción de las excepciones de Nexora a respuestas HTTP."""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from nexora.core.exceptions import (
    ConflictError,
    NotFoundError,
    StorageCorruptedError,
    ValidationFailedError,
)

logger = logging.getLogger(__name__)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(NotFoundError)
    async def handle_not_found(request: Request, exc: NotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(ConflictError)
    async def handle_conflict(request: Request, exc: ConflictError) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(ValidationFailedError)
    async def handle_validation_failed(
        request: Request, exc: ValidationFailedError
    ) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    @app.exception_handler(StorageCorruptedError)
    async def handle_storage_corrupted(
        request: Request, exc: StorageCorruptedError
    ) -> JSONResponse:
        logger.error("%s", exc)
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Error interno de almacenamiento. Revisa los registros del servidor."
            },
        )
