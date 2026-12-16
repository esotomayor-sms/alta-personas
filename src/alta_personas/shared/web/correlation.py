"""Middleware ASGI de correlación y límite de cuerpo."""

from __future__ import annotations

import logging
import time
import uuid
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from alta_personas.shared.web.problem import (
    crear_respuesta_error,
    crear_respuesta_error_interno,
    registrar_error_interno,
)

logger = logging.getLogger("alta_personas")

LIMITE_CUERPO = 8192  # 8 KB


class MiddlewareCorrelacion:
    """Genera correlation_id, limita el cuerpo y registra cada petición HTTP."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Procesa una petición HTTP con un cuerpo acotado y reproducible."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        correlation_id = str(uuid.uuid4())
        scope.setdefault("state", {})["correlation_id"] = correlation_id
        inicio = time.perf_counter()

        content_length = _content_length(scope)
        if content_length is not None and content_length > LIMITE_CUERPO:
            await self._responder_cuerpo_demasiado_grande(scope, receive, send, correlation_id)
            self._registrar(scope, 413, inicio, correlation_id)
            return

        body = await _leer_cuerpo_acotado(receive)
        if body is None:
            await self._responder_cuerpo_demasiado_grande(scope, receive, send, correlation_id)
            self._registrar(scope, 413, inicio, correlation_id)
            return

        response_status: int | None = None

        async def send_con_correlacion(message: Message) -> None:
            nonlocal response_status
            if message["type"] == "http.response.start":
                response_status = int(message["status"])
                headers = list(message.get("headers", []))
                if not any(key.lower() == b"x-correlation-id" for key, _ in headers):
                    headers.append((b"x-correlation-id", correlation_id.encode("ascii")))
                message["headers"] = headers
            await send(message)

        replayed = False

        async def receive_replay() -> Message:
            nonlocal replayed
            if replayed:
                return {"type": "http.request", "body": b"", "more_body": False}
            replayed = True
            return {"type": "http.request", "body": body, "more_body": False}

        try:
            await self.app(scope, receive_replay, send_con_correlacion)
        except Exception as exc:
            # Starlette relanza toda excepción después de su handler 500 para que el servidor
            # la registre con traceback (Uvicorn lo hace en `uvicorn.error`). Se contiene acá:
            # se registra solo la clase y el correlation_id y no se relanza.
            registrar_error_interno(correlation_id, exc)
            if response_status is None:
                respuesta = crear_respuesta_error_interno(correlation_id)
                await respuesta(scope, receive_replay, send_con_correlacion)
            self._registrar(scope, 500, inicio, correlation_id)
        else:
            self._registrar(scope, response_status or 500, inicio, correlation_id)

    async def _responder_cuerpo_demasiado_grande(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
        correlation_id: str,
    ) -> None:
        """Envía la respuesta segura para un cuerpo que supera el límite."""
        response = crear_respuesta_error(
            status=413,
            code="CUERPO_DEMASIADO_GRANDE",
            title="Cuerpo demasiado grande.",
            detail="El cuerpo excede el tamaño permitido.",
            correlation_id=correlation_id,
            allow="POST",
        )
        await response(scope, receive, send)

    def _registrar(self, scope: Scope, status: int, inicio: float, correlation_id: str) -> None:
        """Registra solamente los metadatos permitidos de la petición."""
        duration_ms = (time.perf_counter() - inicio) * 1000
        logger.info(
            "Petición procesada",
            extra={
                "method": scope["method"],
                "path_template": _obtener_path_template(scope),
                "status": status,
                "duration_ms": round(duration_ms, 2),
                "correlation_id": correlation_id,
            },
        )


def _content_length(scope: Scope) -> int | None:
    """Devuelve Content-Length si es un entero válido."""
    for key, value in scope["headers"]:
        if key.lower() != b"content-length":
            continue
        try:
            length = int(value)
        except ValueError:
            return None
        return length if length >= 0 else None
    return None


async def _leer_cuerpo_acotado(receive: Receive) -> bytes | None:
    """Lee y conserva a lo sumo los primeros 8193 bytes del cuerpo.

    ``None`` representa desborde. El middleware deja de solicitar eventos apenas
    detecta el byte 8193 y nunca entrega un cuerpo incompleto al router.
    """
    chunks: list[bytes] = []
    total = 0

    while True:
        message = await receive()
        if message["type"] == "http.disconnect":
            return b""
        if message["type"] != "http.request":
            continue

        chunk = message.get("body", b"")
        remaining = LIMITE_CUERPO - total
        if len(chunk) > remaining:
            # Solo se inspecciona el byte que cruza el límite; no se almacena el resto.
            return None
        chunks.append(chunk)
        total += len(chunk)
        if not message.get("more_body", False):
            return b"".join(chunks)


def _obtener_path_template(scope: Scope) -> str:
    """Obtiene la plantilla de ruta sin registrar el path recibido."""
    route: Any = scope.get("route")
    if route is not None and hasattr(route, "path"):
        return str(route.path)
    return "<unmatched>"
