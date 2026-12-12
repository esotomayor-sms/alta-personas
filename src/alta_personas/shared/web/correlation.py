"""Middleware de correlación y límite de cuerpo."""

from __future__ import annotations

import logging
import time
import uuid

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.types import ASGIApp

logger = logging.getLogger("alta_personas")

LIMITE_CUERPO = 8192  # 8 KB


class MiddlewareCorrelacion(BaseHTTPMiddleware):
    """Middleware que genera correlation_id, mide duración y limita el cuerpo."""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        # Generar correlation_id (UUID v4 canónico)
        correlation_id = str(uuid.uuid4())

        # Guardar en el estado de la request
        request.state.correlation_id = correlation_id

        # Verificar Content-Length si está presente
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                length = int(content_length)
                if length > LIMITE_CUERPO:
                    from alta_personas.shared.web.problem import crear_respuesta_error

                    return crear_respuesta_error(
                        status=413,
                        code="CUERPO_DEMASIADO_GRANDE",
                        title="Cuerpo demasiado grande.",
                        detail="El cuerpo excede el tamaño permitido.",
                        correlation_id=correlation_id,
                    )
            except ValueError:
                pass  # Content-Length inválido, se ignora

        inicio = time.perf_counter()

        # Procesar request
        response = await call_next(request)

        duracion_ms = (time.perf_counter() - inicio) * 1000

        # Agregar header de correlación
        response.headers["X-Correlation-ID"] = correlation_id

        # Log sin datos de la persona
        logger.info(
            "Petición procesada",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": round(duracion_ms, 2),
                "correlation_id": correlation_id,
            },
        )

        return response
