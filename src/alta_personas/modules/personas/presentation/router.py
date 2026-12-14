"""Router de la API de personas."""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Generator
from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from alta_personas.modules.personas.application.alta_persona import AltaPersona
from alta_personas.modules.personas.application.dto import DatosAlta
from alta_personas.modules.personas.domain.persona import TipoDocumento
from alta_personas.modules.personas.presentation.schemas import EntradaAltaPersona
from alta_personas.shared.web.problem import crear_respuesta_error

logger = logging.getLogger("alta_personas")

router = APIRouter(prefix="/personas", tags=["personas"])

# Content-Type debe ser application/json (case-insensitive), máximo 256 bytes
_MAX_CONTENT_TYPE_LEN = 256
_RE_MEDIA_TYPE = re.compile(r"^application/json$", re.IGNORECASE)

# El cuerpo real se limita en el middleware y al leer
_MAX_CUERPO = 8192


def _validar_content_type(content_type: str | None, correlation_id: str) -> JSONResponse | None:
    """Valida Content-Type según contrato.

    Returns None si es válido, o una respuesta 422 si es inválido.
    """
    if content_type is None:
        return crear_respuesta_error(
            status=422,
            code="ENTRADA_INVALIDA",
            title="Entrada inválida.",
            detail="La entrada no es válida.",
            correlation_id=correlation_id,
        )

    # Máximo 256 bytes
    if len(content_type) > _MAX_CONTENT_TYPE_LEN:
        return crear_respuesta_error(
            status=422,
            code="ENTRADA_INVALIDA",
            title="Entrada inválida.",
            detail="La entrada no es válida.",
            correlation_id=correlation_id,
        )

    # CR-03: Validar sintaxis completa de Content-Type
    # Separar media type de parámetros
    parts = content_type.split(";", 1)
    media_type = parts[0].strip()

    # Debe ser application/json (case-insensitive)
    if not _RE_MEDIA_TYPE.fullmatch(media_type):
        return crear_respuesta_error(
            status=422,
            code="ENTRADA_INVALIDA",
            title="Entrada inválida.",
            detail="La entrada no es válida.",
            correlation_id=correlation_id,
        )

    # CR-03: Validar parámetros si existen
    if len(parts) > 1:
        params_part = parts[1].strip()
        # Los parámetros deben tener formato name=value
        # Permitir charset=utf-8 y otros parámetros válidos
        if params_part:
            # Validar cada parámetro
            # CR-03: RFC 7230 token = 1*tchar (alphanum / !#$%&'*+-.^_`|~)
            tchar = r"[a-zA-Z0-9!#$%&'*+\-.^_`|~]"
            param_ptn = re.compile(f"^{tchar}+={tchar}+$")
            # Dividir por ; para múltiples parámetros
            param_strs = [p.strip() for p in params_part.split(";") if p.strip()]
            for param_str in param_strs:
                # Verificar que es un parámetro válido (name=value)
                if not param_ptn.fullmatch(param_str):
                    return crear_respuesta_error(
                        status=422,
                        code="ENTRADA_INVALIDA",
                        title="Entrada inválida.",
                        detail="La entrada no es válida.",
                        correlation_id=correlation_id,
                    )

    return None


def _parsear_json_sin_duplicados(body: bytes) -> dict[str, Any]:
    """Parsea JSON detectando claves repetidas.

    CR-04: Decodifica UTF-8 estricto antes de parsear JSON.
    Rechaza cuerpos codificados en UTF-16 o UTF-32.
    """
    # CR-04: Decodificar UTF-8 estricto
    try:
        body_str = body.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("Cuerpo no es UTF-8 válido") from None

    claves_vistas: set[str] = set()

    def detectar_duplicados(pares: list[tuple[str, Any]]) -> dict[str, Any]:
        resultado: dict[str, Any] = {}
        for clave, valor in pares:
            if clave in claves_vistas:
                raise ValueError(f"Clave duplicada: {clave}")
            claves_vistas.add(clave)
            resultado[clave] = valor
        return resultado

    data: dict[str, Any] = json.loads(body_str, object_pairs_hook=detectar_duplicados)
    return data


@router.post("")
async def alta_persona(
    request: Request,
    servicio: Annotated[AltaPersona, Depends(_obtener_alta_persona)],
) -> JSONResponse:
    """Da de alta una persona."""
    correlation_id: str = getattr(request.state, "correlation_id", "desconocido")

    # Verificar Content-Type (máximo 256 bytes, media type application/json)
    content_type = request.headers.get("content-type")
    error_ct = _validar_content_type(content_type, correlation_id)
    if error_ct:
        return error_ct

    # Verificar que no haya query parameters
    if request.url.query:
        return crear_respuesta_error(
            status=422,
            code="ENTRADA_INVALIDA",
            title="Entrada inválida.",
            detail="La entrada no es válida.",
            correlation_id=correlation_id,
        )

    # Leer y parsear body
    body = await request.body()

    # CR-02: Verificar tamaño real del cuerpo (sin confiar en Content-Length)
    if len(body) > _MAX_CUERPO:
        return crear_respuesta_error(
            status=413,
            code="CUERPO_DEMASIADO_GRANDE",
            title="Cuerpo demasiado grande.",
            detail="El cuerpo excede el tamaño permitido.",
            correlation_id=correlation_id,
        )

    try:
        datos_json = _parsear_json_sin_duplicados(body)
    except (json.JSONDecodeError, ValueError):
        return crear_respuesta_error(
            status=422,
            code="ENTRADA_INVALIDA",
            title="Entrada inválida.",
            detail="La entrada no es válida.",
            correlation_id=correlation_id,
        )

    # Validar con Pydantic
    try:
        entrada = EntradaAltaPersona.model_validate(datos_json)
    except ValidationError:
        return crear_respuesta_error(
            status=422,
            code="ENTRADA_INVALIDA",
            title="Entrada inválida.",
            detail="La entrada no es válida.",
            correlation_id=correlation_id,
        )

    # CR-15: Usar date.fromisoformat según design.md, no dateutil.parser
    # La validación de formato ya la hace Pydantic en el schema
    try:
        fecha_nac = date.fromisoformat(entrada.fecha_nacimiento)
    except ValueError:
        return crear_respuesta_error(
            status=422,
            code="ENTRADA_INVALIDA",
            title="Entrada inválida.",
            detail="La entrada no es válida.",
            correlation_id=correlation_id,
        )

    # Crear comando
    tipo_doc = TipoDocumento(entrada.tipo_documento)
    datos = DatosAlta(
        nombre=entrada.nombre,
        apellido=entrada.apellido,
        tipo_documento=tipo_doc,
        numero_documento=entrada.numero_documento,
        fecha_nacimiento=fecha_nac,
        email=entrada.email,
    )

    # Ejecutar caso de uso
    resultado = servicio.ejecutar(datos)

    return JSONResponse(
        status_code=201,
        content=resultado.model_dump(mode="json"),
        media_type="application/json",
    )


def _obtener_alta_persona(request: Request) -> Generator[AltaPersona, None, None]:
    """Obtiene el caso de uso AltaPersona desde wiring.py.

    NOTA: Esta función delega en wiring.obtener_alta_persona para no duplicar
    la composición ni importar infraestructura en presentation.
    """
    from alta_personas.wiring import obtener_alta_persona

    yield from obtener_alta_persona(request)
