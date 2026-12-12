"""Router de la API de personas."""

from __future__ import annotations

import json
import logging
from collections.abc import Generator
from typing import Annotated, Any

from dateutil.parser import parse as parse_date
from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from alta_personas.modules.personas.application.alta_persona import AltaPersona
from alta_personas.modules.personas.application.dto import DatosAlta
from alta_personas.modules.personas.domain.persona import TipoDocumento
from alta_personas.modules.personas.infrastructure.repositorio_sql import RepositorioPersonasSQL
from alta_personas.modules.personas.presentation.schemas import EntradaAltaPersona
from alta_personas.shared.web.problem import crear_respuesta_error

logger = logging.getLogger("alta_personas")

router = APIRouter(prefix="/personas", tags=["personas"])


def obtener_alta_persona(request: Request) -> Generator[AltaPersona, None, None]:
    """Obtiene el caso de uso AltaPersona con su repositorio."""
    session = request.app.state.sessionmaker()
    clock = request.app.state.clock
    repositorio = RepositorioPersonasSQL(session)

    try:
        yield AltaPersona(repositorio, clock)
    finally:
        session.close()


def _parsear_json_sin_duplicados(body: bytes) -> dict[str, Any]:
    """Parsea JSON detectando claves repetidas."""
    claves_vistas: set[str] = set()

    def detectar_duplicados(pares: list[tuple[str, Any]]) -> dict[str, Any]:
        resultado: dict[str, Any] = {}
        for clave, valor in pares:
            if clave in claves_vistas:
                raise ValueError(f"Clave duplicada: {clave}")
            claves_vistas.add(clave)
            resultado[clave] = valor
        return resultado

    data: dict[str, Any] = json.loads(body, object_pairs_hook=detectar_duplicados)
    return data


@router.post("")
async def alta_persona(
    request: Request,
    servicio: Annotated[AltaPersona, Depends(obtener_alta_persona)],
) -> JSONResponse:
    """Da de alta una persona."""
    correlation_id: str = getattr(request.state, "correlation_id", "desconocido")

    # Verificar Content-Type
    content_type = request.headers.get("content-type", "")
    media_type = content_type.split(";")[0].strip().lower()
    if media_type != "application/json":
        return crear_respuesta_error(
            status=422,
            code="ENTRADA_INVALIDA",
            title="Entrada inválida.",
            detail="La entrada no es válida.",
            correlation_id=correlation_id,
        )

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
    except Exception:
        return crear_respuesta_error(
            status=422,
            code="ENTRADA_INVALIDA",
            title="Entrada inválida.",
            detail="La entrada no es válida.",
            correlation_id=correlation_id,
        )

    # Convertir fecha_nacimiento de string a date
    try:
        fecha_nac = parse_date(entrada.fecha_nacimiento).date()
    except Exception:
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
