"""Router de la API de personas."""

from __future__ import annotations

import json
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

router = APIRouter(prefix="/personas", tags=["personas"])

# Content-Type debe ser application/json (case-insensitive), máximo 256 bytes.
# Gramática de media type de HTTP (RFC 9110 §8.3.1 y §5.6): token, quoted-string y OWS.
_MAX_CONTENT_TYPE_LEN = 256
_TCHARS = r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+"
_QUOTED_STRING = r'"(?:[\t \x21\x23-\x5B\x5D-\x7E\x80-\xFF]|\\[\t \x20-\x7E\x80-\xFF])*"'
_PARAMETRO = rf"{_TCHARS}=(?:{_TCHARS}|{_QUOTED_STRING})"
# Cada tramo de OWS tiene un solo lugar posible en la expresión: sin ambigüedad no hay
# retroceso exponencial (ReDoS) con cadenas de `;` y blancos.
_RE_CONTENT_TYPE = re.compile(
    rf"[ \t]*(?P<tipo>{_TCHARS})/(?P<subtipo>{_TCHARS})[ \t]*(?:;[ \t]*(?:{_PARAMETRO}[ \t]*)?)*"
)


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

    # Sintaxis completa del media type; los parámetros válidos se ignoran (requirements.md §1.1)
    coincidencia = _RE_CONTENT_TYPE.fullmatch(content_type)
    if coincidencia is None or (
        coincidencia["tipo"].lower(),
        coincidencia["subtipo"].lower(),
    ) != ("application", "json"):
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

    try:
        data: dict[str, Any] = json.loads(body_str, object_pairs_hook=detectar_duplicados)
    except RecursionError:
        # Anidamiento que excede el límite del intérprete: no es una Entrada de Alta.
        raise ValueError("JSON demasiado anidado") from None
    if _contiene_surrogate_suelto(data):
        raise ValueError("JSON con surrogates sueltos") from None
    return data


def _contiene_surrogate_suelto(valor: Any) -> bool:
    """Indica si alguna clave o string tiene un surrogate sin pareja (`\\ud800`).

    Un JSON así no es interoperable (RFC 8259 §8.2, RFC 7493 §2.1) y no se puede guardar como
    UTF-8. Recorre la estructura sin recursión: el cuerpo puede venir muy anidado.
    """
    pendientes = [valor]
    while pendientes:
        actual = pendientes.pop()
        if isinstance(actual, str):
            if any("\ud800" <= caracter <= "\udfff" for caracter in actual):
                return True
        elif isinstance(actual, dict):
            pendientes.extend(actual.keys())
            pendientes.extend(actual.values())
        elif isinstance(actual, list):
            pendientes.extend(actual)
    return False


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

    # El límite real de 8.192 bytes lo aplica MiddlewareCorrelacion antes de enrutar.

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
