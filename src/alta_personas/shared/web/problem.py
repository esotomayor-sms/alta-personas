"""Manejo de errores como ProblemDetails (RFC 7807)."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from alta_personas.shared.kernel import AppError

logger = logging.getLogger("alta_personas")


class ProblemDetails(BaseModel):
    """Modelo para respuestas de error según RFC 7807."""

    type: str = "about:blank"
    title: str
    status: int
    detail: str
    code: str
    correlation_id: str


def crear_respuesta_error(
    status: int,
    code: str,
    title: str,
    detail: str,
    correlation_id: str,
    allow: str | None = None,
) -> JSONResponse:
    """Crea una respuesta JSON con ProblemDetails."""
    body = ProblemDetails(
        title=title,
        status=status,
        detail=detail,
        code=code,
        correlation_id=correlation_id,
    )
    return JSONResponse(
        status_code=status,
        content=body.model_dump(),
        media_type="application/problem+json",
        headers={"X-Correlation-ID": correlation_id, **({"Allow": allow} if allow else {})},
    )


def registrar_error_interno(correlation_id: str, exc: BaseException) -> None:
    """Registra un error interno solo con la clase de la excepción y el correlation_id.

    Nunca registra el mensaje ni el traceback: pueden traer Datos de la Persona o parámetros SQL.
    """
    logger.error(
        "Error interno",
        extra={
            "correlation_id": correlation_id,
            "exc_class": type(exc).__name__,
        },
    )


def crear_respuesta_error_interno(correlation_id: str) -> JSONResponse:
    """ProblemDetails fijo del 500 (design.md §5)."""
    return crear_respuesta_error(
        status=500,
        code="ERROR_INTERNO",
        title="Error interno.",
        detail="Error interno.",
        correlation_id=correlation_id,
    )


def registrar_handlers(app: FastAPI) -> None:
    """Registra los handlers de excepciones en la aplicación."""

    @app.exception_handler(AppError)
    async def handler_app_error(request: Request, exc: AppError) -> JSONResponse:
        correlation_id = getattr(request.state, "correlation_id", "desconocido")
        return crear_respuesta_error(
            status=exc.status,
            code=exc.code,
            title=exc.title,
            detail=exc.detail,
            correlation_id=correlation_id,
        )

    @app.exception_handler(404)
    async def handler_404(request: Request, exc: Any) -> JSONResponse:
        correlation_id = getattr(request.state, "correlation_id", "desconocido")
        return crear_respuesta_error(
            status=404,
            code="RECURSO_NO_ENCONTRADO",
            title="Recurso no encontrado.",
            detail="El recurso no existe.",
            correlation_id=correlation_id,
        )

    @app.exception_handler(405)
    async def handler_405(request: Request, exc: Any) -> JSONResponse:
        correlation_id = getattr(request.state, "correlation_id", "desconocido")
        return crear_respuesta_error(
            status=405,
            code="METODO_NO_PERMITIDO",
            title="Método no permitido.",
            detail="El método no está permitido.",
            correlation_id=correlation_id,
            allow="POST",
        )

    @app.exception_handler(Exception)
    async def handler_500(request: Request, exc: Exception) -> JSONResponse:
        # Solo se alcanza si la falla ocurre fuera de MiddlewareCorrelacion, que es quien
        # contiene las excepciones de la petición sin relanzarlas al servidor ASGI.
        correlation_id = getattr(request.state, "correlation_id", "desconocido")
        registrar_error_interno(correlation_id, exc)
        return crear_respuesta_error_interno(correlation_id)
