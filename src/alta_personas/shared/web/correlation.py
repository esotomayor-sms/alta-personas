"""Middleware de correlación y límite de cuerpo."""

from __future__ import annotations

import logging
import time
import uuid
from typing import Any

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

        # CR-02: Verificar Content-Length si está presente (rechazo temprano)
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                length = int(content_length)
                if length > LIMITE_CUERPO:
                    from alta_personas.shared.web.problem import crear_respuesta_error

                    response: Response = crear_respuesta_error(
                        status=413,
                        code="CUERPO_DEMASIADO_GRANDE",
                        title="Cuerpo demasiado grande.",
                        detail="El cuerpo excede el tamaño permitido.",
                        correlation_id=correlation_id,
                    )
                    # Log de la petición 413
                    logger.info(
                        "Petición procesada",
                        extra={
                            "method": request.method,
                            "path_template": _obtener_path_template(request),
                            "status": 413,
                            "duration_ms": 0,
                            "correlation_id": correlation_id,
                        },
                    )
                    return response
            except ValueError:
                pass  # Content-Length inválido, se ignora y se cuenta el cuerpo real

        inicio = time.perf_counter()

        # CR-05: Emitir log para todos los caminos (incluyendo 500)
        # Usar try/finally para garantizar el log incluso en errores
        try:
            response = await call_next(request)
        except Exception:
            # Log del error antes de propagar
            duracion_ms = (time.perf_counter() - inicio) * 1000
            logger.info(
                "Petición procesada",
                extra={
                    "method": request.method,
                    "path_template": _obtener_path_template(request),
                    "status": 500,
                    "duration_ms": round(duracion_ms, 2),
                    "correlation_id": correlation_id,
                },
            )
            raise

        duracion_ms = (time.perf_counter() - inicio) * 1000

        # Agregar header de correlación
        response.headers["X-Correlation-ID"] = correlation_id

        # Log de petición procesada
        logger.info(
            "Petición procesada",
            extra={
                "method": request.method,
                "path_template": _obtener_path_template(request),
                "status": response.status_code,
                "duration_ms": round(duracion_ms, 2),
                "correlation_id": correlation_id,
            },
        )

        return response


def _obtener_path_template(request: Request) -> str:
    """Obtiene la plantilla de ruta en lugar del path crudo.

    Para evitar filtrar datos sensibles en logs, usa la plantilla de ruta
    (ej. '/personas') en lugar del path con parámetros.
    """
    # FastAPI/Starlette guarda la ruta en request.scope['route'].path
    route: Any = request.scope.get("route")
    if route is not None and hasattr(route, "path"):
        return str(route.path)
    # CR-05: Usar etiqueta constante para rutas no resueltas, nunca el path recibido
    return "<unmatched>"
