# Spec: FEAT-000 | Req: REQ-01.1-REQ-01.10 | Property: PROP-01 to PROP-05
"""Property evidence for Persona Alta through the real application factory."""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import UUID

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from hypothesis import example, given
from hypothesis import strategies as st
from pydantic import SecretStr
from sqlalchemy import func, select

from alta_personas.app import crear_app
from alta_personas.modules.personas.infrastructure.tabla_personas import personas
from alta_personas.shared.db import metadata
from alta_personas.shared.settings import Settings


class ClockFijo:
    """Reloj UTC inyectable para cada ejemplo."""

    def __init__(self, hoy: date) -> None:
        self._hoy = hoy

    def now(self) -> datetime:
        return datetime.combine(self._hoy, datetime.min.time(), tzinfo=UTC)


@asynccontextmanager
async def _cliente(hoy: date) -> AsyncIterator[tuple[AsyncClient, FastAPI]]:
    """Construye crear_app real y administra el esquema del transporte ASGI."""
    app = crear_app(Settings(database_url=SecretStr("sqlite://")), ClockFijo(hoy))
    engine = app.state.engine
    metadata.create_all(engine)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield client, app
    finally:
        metadata.drop_all(engine)
        engine.dispose()


def _filas(app: FastAPI) -> list[dict[str, Any]]:
    with app.state.sessionmaker() as session:
        return [dict(row) for row in session.execute(select(personas)).mappings()]


def _cantidad_personas(app: FastAPI) -> int:
    with app.state.sessionmaker() as session:
        return int(session.scalar(select(func.count()).select_from(personas)) or 0)


def _umbral_mayoria(nacimiento: date) -> date | None:
    """Oráculo independiente: cumple 18 el aniversario o el 1 de marzo."""
    year = nacimiento.year + 18
    if year > 9999:
        return None
    try:
        return date(year, nacimiento.month, nacimiento.day)
    except ValueError:
        return date(year, 3, 1)


def _maximo_nacimiento_adulto(hoy: date) -> date:
    """Devuelve el último nacimiento cuyo umbral independiente ya venció."""
    year = hoy.year - 18
    try:
        return date(year, hoy.month, hoy.day)
    except ValueError:
        return date(year, 2, 28)


def _texto_persona() -> st.SearchStrategy[str]:
    primero = st.characters(exclude_categories=("C", "Z"))
    resto = st.text(alphabet=st.characters(exclude_categories=("C",)), min_size=0, max_size=99)
    return st.builds(lambda inicio, cola: inicio + cola, primero, resto)


def _dni() -> st.SearchStrategy[str]:
    return st.one_of(
        st.integers(1_000_000, 9_999_999).map(str),
        st.integers(10_000_000, 99_999_999).map(str),
    )


def _pasaporte() -> st.SearchStrategy[str]:
    return st.text(alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", min_size=6, max_size=9)


def _documento() -> st.SearchStrategy[tuple[str, str]]:
    return st.one_of(
        st.tuples(st.just("DNI"), _dni()),
        st.tuples(st.just("PASAPORTE"), _pasaporte()),
    )


@st.composite
def _documentos_prop02(st_draw: st.DrawFn) -> list[tuple[str, str]]:
    """Incluye un número compartido por DNI y PASAPORTE en cada secuencia."""
    numero_compartido = st_draw(_dni())
    compartidos = [("DNI", numero_compartido), ("PASAPORTE", numero_compartido)]
    adicionales = st_draw(
        st.lists(
            _documento().filter(lambda documento: documento not in compartidos),
            min_size=0,
            max_size=2,
            unique=True,
        )
    )
    return [*compartidos, *adicionales]


def _email() -> st.SearchStrategy[str | None]:
    parte = st.text(
        alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.!#$%&'*+/=?^_`{|}~-",
        min_size=1,
        max_size=126,
    )
    return st.one_of(
        st.none(), st.builds(lambda local, dominio: f"{local}@{dominio}", parte, parte)
    )


def _hoy() -> st.SearchStrategy[date]:
    return st.dates(min_value=date(1950, 1, 1), max_value=date(2100, 12, 31))


def _marcador() -> st.SearchStrategy[str]:
    return st.uuids().map(lambda valor: f"MRK{valor.hex}")


@st.composite
def _caso_frontera_mayoria(st_draw: st.DrawFn) -> tuple[date, date]:
    """Fecha uniforme cerca del umbral independiente de mayoría de edad."""
    nacimiento = st_draw(st.dates(min_value=date(1933, 1, 1), max_value=date(2081, 12, 31)))
    umbral = _umbral_mayoria(nacimiento)
    assert umbral is not None
    hoy = umbral + timedelta(days=st_draw(st.integers(min_value=-3, max_value=3)))
    return hoy, nacimiento


def _caso_prop03() -> st.SearchStrategy[tuple[date, date]]:
    """Mezcla fechas uniformes con la frontera de mayoría de edad a ±3 días."""
    uniforme = st.tuples(_hoy(), st.dates(min_value=date(1900, 1, 1), max_value=date(9999, 12, 31)))
    return st.one_of(uniforme, _caso_frontera_mayoria())


def _payload_valido(
    nombre: str,
    apellido: str,
    documento: tuple[str, str],
    nacimiento: date,
    email: str | None,
) -> dict[str, Any]:
    tipo, numero = documento
    payload: dict[str, Any] = {
        "nombre": nombre,
        "apellido": apellido,
        "tipo_documento": tipo,
        "numero_documento": numero,
        "fecha_nacimiento": nacimiento.isoformat(),
    }
    if email is not None:
        payload["email"] = email
    return payload


def _assert_problem(response: Any, status: int, code: str, marcador: str) -> None:
    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["status"] == status
    assert body["code"] == code
    assert marcador not in response.text
    assert all(marcador not in value for value in response.headers.values())


class TestProp01IdaVuelta:
    """PROP-01: una Entrada válida se persiste y retorna sin transformación."""

    @pytest.mark.prop("FEAT-000:PROP-01")
    @pytest.mark.req("FEAT-000:REQ-01.1")
    @pytest.mark.req("FEAT-000:REQ-01.2")
    @given(
        hoy=_hoy(),
        nombre=_texto_persona(),
        apellido=_texto_persona(),
        documento=_documento(),
        email=_email(),
        data=st.data(),
    )
    @pytest.mark.asyncio
    async def test_alta_valida_ida_y_vuelta(
        self,
        hoy: date,
        nombre: str,
        apellido: str,
        documento: tuple[str, str],
        email: str | None,
        data: st.DataObject,
    ) -> None:
        nacimiento = data.draw(
            st.dates(min_value=date(1900, 1, 1), max_value=_maximo_nacimiento_adulto(hoy)),
            label="nacimiento-adulto",
        )
        payload = _payload_valido(nombre, apellido, documento, nacimiento, email)
        async with _cliente(hoy) as (client, app):
            response = await client.post("/personas", json=payload)
            assert response.status_code == 201
            respuesta = response.json()
            assert set(respuesta) == {
                "id",
                "nombre",
                "apellido",
                "tipo_documento",
                "numero_documento",
                "fecha_nacimiento",
                "email",
            }
            esperado = {"id": respuesta["id"], **payload, "email": email}
            assert respuesta == esperado
            identificador = UUID(respuesta["id"])
            assert identificador.version == 4
            assert str(identificador) == respuesta["id"]
            filas = _filas(app)
            assert len(filas) == 1
            assert filas[0] == {
                "id": respuesta["id"],
                "nombre": nombre,
                "apellido": apellido,
                "tipo_documento": documento[0],
                "numero_documento": documento[1],
                "fecha_nacimiento": nacimiento,
                "email": email,
            }

    @pytest.mark.prop("FEAT-000:PROP-01")
    @pytest.mark.req("FEAT-000:REQ-01.1")
    @pytest.mark.asyncio
    async def test_limite_bisiesto_no_incluye_adulto_del_dia_siguiente(self) -> None:
        hoy = date(2024, 2, 29)
        nacimiento = _maximo_nacimiento_adulto(hoy)
        assert nacimiento == date(2006, 2, 28)
        async with _cliente(hoy) as (client, _app):
            response = await client.post(
                "/personas",
                json=_payload_valido("Nombre", "Apellido", ("DNI", "12345678"), nacimiento, None),
            )
        assert response.status_code == 201


class TestProp02UnicidadDocumento:
    """PROP-02: un modelo de primera escritura determina 201 o 409."""

    @pytest.mark.prop("FEAT-000:PROP-02")
    @pytest.mark.req("FEAT-000:REQ-01.3")
    @pytest.mark.req("FEAT-000:REQ-01.4")
    @given(
        hoy=_hoy(),
        documentos=_documentos_prop02(),
        indices=st.lists(st.integers(min_value=0, max_value=3), min_size=1, max_size=20),
        nombres=st.lists(_texto_persona(), min_size=20, max_size=20),
        apellidos=st.lists(_texto_persona(), min_size=20, max_size=20),
        emails=st.lists(_email(), min_size=20, max_size=20),
        data=st.data(),
    )
    @pytest.mark.asyncio
    async def test_secuencia_conserva_primera_alta(
        self,
        hoy: date,
        documentos: list[tuple[str, str]],
        indices: list[int],
        nombres: list[str],
        apellidos: list[str],
        emails: list[str | None],
        data: st.DataObject,
    ) -> None:
        secuencia = [indice % len(documentos) for indice in indices]
        nacimientos = [
            data.draw(
                st.dates(min_value=date(1900, 1, 1), max_value=_maximo_nacimiento_adulto(hoy)),
                label=f"nacimiento-adulto-{posicion}",
            )
            for posicion in range(len(secuencia))
        ]
        primeras: dict[tuple[str, str], dict[str, Any]] = {}
        async with _cliente(hoy) as (client, app):
            for posicion, indice in enumerate(secuencia):
                documento = documentos[indice]
                payload = _payload_valido(
                    nombres[posicion],
                    apellidos[posicion],
                    documento,
                    nacimientos[posicion],
                    emails[posicion],
                )
                response = await client.post("/personas", json=payload)
                if documento in primeras:
                    _assert_problem(response, 409, "DOCUMENTO_DUPLICADO", "MRK-no-reflection")
                else:
                    assert response.status_code == 201
                    primeras[documento] = payload
            filas = _filas(app)
            assert len(filas) == len(primeras)
            persistidas = {
                (fila["tipo_documento"], fila["numero_documento"]): fila for fila in filas
            }
            for documento, primera in primeras.items():
                fila = persistidas[documento]
                assert fila["nombre"] == primera["nombre"]
                assert fila["apellido"] == primera["apellido"]
                assert fila["tipo_documento"] == primera["tipo_documento"]
                assert fila["numero_documento"] == primera["numero_documento"]
                assert fila["fecha_nacimiento"] == date.fromisoformat(primera["fecha_nacimiento"])
                assert fila["email"] == primera.get("email")

    @pytest.mark.prop("FEAT-000:PROP-02")
    @pytest.mark.req("FEAT-000:REQ-01.3")
    @pytest.mark.asyncio
    async def test_mismo_numero_con_tipos_distintos_no_es_duplicado(self) -> None:
        """El Documento incluye tipo y número: DNI y PASAPORTE no colisionan."""
        hoy = date(2024, 1, 1)
        nacimiento = _maximo_nacimiento_adulto(hoy)
        async with _cliente(hoy) as (client, app):
            for tipo in ("DNI", "PASAPORTE"):
                response = await client.post(
                    "/personas",
                    json=_payload_valido(
                        "Nombre", "Apellido", (tipo, "12345678"), nacimiento, None
                    ),
                )
                assert response.status_code == 201
            assert _cantidad_personas(app) == 2


class TestProp03MayoriaEdad:
    """PROP-03: el umbral independiente determina la respuesta y persistencia."""

    @pytest.mark.prop("FEAT-000:PROP-03")
    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.req("FEAT-000:REQ-01.6")
    @given(caso=_caso_prop03(), documento=_documento())
    @example(caso=(date(2023, 2, 28), date(2004, 2, 29)), documento=("DNI", "12345678"))
    @example(caso=(date(2023, 3, 1), date(2004, 2, 29)), documento=("DNI", "12345678"))
    @example(caso=(date(2024, 1, 15), date(2006, 1, 15)), documento=("DNI", "12345678"))
    @example(caso=(date(2024, 1, 15), date(2006, 1, 16)), documento=("DNI", "12345678"))
    @example(caso=(date(2100, 12, 31), date(9999, 12, 31)), documento=("DNI", "12345678"))
    @pytest.mark.asyncio
    async def test_umbral_de_mayoria_de_edad(
        self, caso: tuple[date, date], documento: tuple[str, str]
    ) -> None:
        hoy, nacimiento = caso
        payload = _payload_valido("Nombre", "Apellido", documento, nacimiento, None)
        umbral = _umbral_mayoria(nacimiento)
        async with _cliente(hoy) as (client, app):
            response = await client.post("/personas", json=payload)
            if umbral is not None and hoy >= umbral:
                assert response.status_code == 201
                assert _cantidad_personas(app) == 1
            else:
                _assert_problem(response, 422, "ENTRADA_INVALIDA", "MRK-no-reflection")
                assert _cantidad_personas(app) == 0


def _mutaciones_invalidas() -> st.SearchStrategy[tuple[str, Any]]:
    """Genera cada familia inválida de PROP-04 sin descartar ejemplos."""
    tipo_equivocado = st.one_of(
        st.integers(min_value=-99_999, max_value=99_999).filter(lambda valor: valor != 422),
        st.floats(allow_nan=False, allow_infinity=False),
        st.booleans(),
        st.lists(st.integers(), max_size=3),
        st.dictionaries(st.text(min_size=1, max_size=5), st.integers(), max_size=3),
        st.none(),
    )
    texto_blanco = st.text(alphabet=" \t\r\n", min_size=1, max_size=100)
    texto_amplio = st.text(
        alphabet=st.characters(exclude_categories=("Cs",)), min_size=0, max_size=1000
    )
    texto_largo = texto_amplio.filter(lambda texto: len(texto) > 100)
    texto_control = st.builds(
        lambda antes, despues: f"{antes}\x00{despues}",
        texto_amplio.filter(lambda texto: len(texto) <= 50),
        texto_amplio.filter(lambda texto: len(texto) <= 50),
    )
    tipo_documento_invalido = texto_amplio.filter(lambda texto: texto not in {"DNI", "PASAPORTE"})
    numero_dni_invalido = texto_amplio.filter(
        lambda texto: not (texto.isascii() and texto.isdigit() and 7 <= len(texto) <= 8)
    )
    numero_pasaporte_invalido = texto_amplio.filter(
        lambda texto: not (texto.isascii() and texto.isalnum() and 6 <= len(texto) <= 9)
    )
    fecha_invalida = st.one_of(
        st.sampled_from(["1899-12-31", "1900-02-30", "no-es-fecha"]),
        st.dates(min_value=date(1, 1, 1), max_value=date(1899, 12, 31)).map(date.isoformat),
    )
    email_invalido = texto_amplio.filter(lambda texto: "@" not in texto or len(texto) > 254)
    content_type_invalido = st.one_of(
        st.sampled_from(
            [
                "text/plain",
                "application/xml",
                "application/x-www-form-urlencoded",
                "multipart/form-data",
                "application/json-patch+json",
                "application/jsonx",
                "application/",
                ";charset=utf-8",
                "",
            ]
        ),
        st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=1, max_size=128).map(
            lambda sufijo: f"text/{sufijo}"
        ),
    )
    return st.one_of(
        st.just(("extra", None)),
        st.tuples(
            st.just("missing"),
            st.sampled_from(
                ["nombre", "apellido", "tipo_documento", "numero_documento", "fecha_nacimiento"]
            ),
        ),
        st.tuples(
            st.just("tipo_equivocado"),
            st.tuples(
                st.sampled_from(
                    [
                        "nombre",
                        "apellido",
                        "tipo_documento",
                        "numero_documento",
                        "fecha_nacimiento",
                        "email",
                    ]
                ),
                tipo_equivocado,
            ),
        ),
        st.tuples(
            st.just("texto"),
            st.tuples(
                st.sampled_from(["nombre", "apellido"]),
                st.one_of(st.just(""), texto_blanco, texto_largo, texto_control),
            ),
        ),
        st.tuples(st.just("tipo_documento"), tipo_documento_invalido),
        st.tuples(
            st.just("numero_documento"),
            st.tuples(
                st.sampled_from(["DNI", "PASAPORTE"]),
                st.one_of(numero_dni_invalido, numero_pasaporte_invalido),
            ),
        ),
        st.tuples(st.just("fecha"), fecha_invalida),
        st.tuples(st.just("email"), email_invalido),
        st.just(("claves_duplicadas", None)),
        st.tuples(
            st.just("no_objeto"),
            st.one_of(
                st.lists(st.text(max_size=20), max_size=3), st.text(max_size=100), st.integers()
            ),
        ),
        st.just(("no_json", None)),
        st.just(("content_type_ausente", None)),
        st.tuples(st.just("content_type"), content_type_invalido),
        st.just(("query", None)),
        st.just(("413_declarado", None)),
        st.just(("413_falso", None)),
        st.just(("413_sin_declarar", None)),
    )


def _valores_invalidos(
    mutacion: tuple[str, Any], solicitud: tuple[str, bytes, dict[str, str], bool]
) -> tuple[Any, ...]:
    """Extrae los valores inválidos exactos que realmente se enviaron."""
    familia, valor = mutacion
    _, cuerpo, headers, _ = solicitud
    if familia == "content_type":
        return (headers["Content-Type"],)
    if familia in {"no_json", "413_declarado", "413_falso", "413_sin_declarar"}:
        return ()
    enviado = json.loads(cuerpo)
    if familia == "tipo_equivocado":
        return (enviado[valor[0]],)
    if familia == "texto":
        return (enviado[valor[0]],)
    if familia in {"tipo_documento", "fecha", "email"}:
        campo = {
            "tipo_documento": "tipo_documento",
            "fecha": "fecha_nacimiento",
            "email": "email",
        }[familia]
        return (enviado[campo],)
    if familia == "numero_documento":
        return (enviado["numero_documento"],)
    if familia == "no_objeto":
        return (enviado,)
    return ()


def _valores_hoja(valor: Any) -> list[Any]:
    if isinstance(valor, dict):
        return [hoja for item in valor.values() for hoja in _valores_hoja(item)]
    if isinstance(valor, list):
        return [hoja for item in valor for hoja in _valores_hoja(item)]
    return [valor]


def _contiene_valor(valor: Any, contenido: Any) -> bool:
    if type(contenido) is type(valor) and contenido == valor:
        return True
    if isinstance(contenido, dict):
        return any(_contiene_valor(valor, item) for item in contenido.values())
    if isinstance(contenido, list):
        return any(_contiene_valor(valor, item) for item in contenido)
    return False


def _assert_no_refleja_valores(response: Any, valores: tuple[Any, ...]) -> None:
    contenido = response.json()
    for valor in valores:
        assert not _contiene_valor(valor, contenido)
        for hoja in _valores_hoja(valor):
            assert not _contiene_valor(hoja, contenido)
            if isinstance(hoja, str) and hoja:
                assert all(hoja != encabezado for encabezado in response.headers.values())


def _solicitud_invalida(
    marcador: str, mutacion: tuple[str, Any], marcador_query: str | None = None
) -> tuple[str, bytes, dict[str, str], bool]:
    """Construye una solicitud de PROP-04 y conserva el marcador en ella."""
    familia, valor = mutacion
    payload = _payload_valido(
        f"Nombre{marcador}",
        f"Apellido{marcador}",
        ("DNI", "34567890"),
        date(1990, 1, 1),
        f"{marcador}@example.test",
    )
    url = "/personas"
    headers = {"Content-Type": "application/json", "X-Marcador": marcador}
    transmitir_sin_longitud = False

    if familia == "extra":
        payload[f"extra{marcador}"] = marcador
    elif familia == "missing":
        del payload[valor]
    elif familia == "tipo_equivocado":
        campo, tipo = valor
        if isinstance(tipo, list):
            tipo = [*tipo, marcador]
        elif isinstance(tipo, dict):
            tipo = {**tipo, marcador: marcador}
        payload[campo] = tipo
    elif familia == "texto":
        campo, texto = valor
        payload[campo] = f"{marcador}\x00" if not texto.strip() else f"{texto}{marcador}"
    elif familia == "tipo_documento":
        payload["tipo_documento"] = f"{valor}{marcador}"
    elif familia == "numero_documento":
        tipo, numero = valor
        payload["tipo_documento"] = tipo
        payload["numero_documento"] = f"{numero}{marcador}"
    elif familia == "fecha":
        payload["fecha_nacimiento"] = f"{valor}{marcador}"
    elif familia == "email":
        payload["email"] = f"{valor}{marcador}"
    elif familia == "claves_duplicadas":
        return (
            url,
            (
                f'{{"nombre":"Nombre{marcador}","nombre":"Otro{marcador}",'
                f'"apellido":"Apellido{marcador}","tipo_documento":"DNI",'
                '"numero_documento":"34567890","fecha_nacimiento":"1990-01-01"}'
            ).encode(),
            headers,
            transmitir_sin_longitud,
        )
    elif familia == "no_objeto":
        return url, json.dumps(valor).encode(), headers, transmitir_sin_longitud
    elif familia == "no_json":
        return url, f"no-json-{marcador}".encode(), headers, transmitir_sin_longitud
    elif familia == "content_type_ausente":
        return (
            url,
            json.dumps(payload, ensure_ascii=False).encode(),
            {"X-Marcador": marcador},
            False,
        )
    elif familia == "content_type":
        headers["Content-Type"] = valor
    elif familia == "query":
        url = f"/personas?marcador={marcador_query or marcador}"
    elif familia.startswith("413_"):
        cuerpo = (f"{marcador}:" + "x" * 8193).encode()
        if familia == "413_declarado":
            headers["Content-Length"] = str(len(cuerpo))
        elif familia == "413_falso":
            headers["Content-Length"] = "0"
        else:
            transmitir_sin_longitud = True
        return url, cuerpo, headers, transmitir_sin_longitud

    return url, json.dumps(payload, ensure_ascii=False).encode(), headers, transmitir_sin_longitud


async def _enviar_solicitud(
    client: AsyncClient, solicitud: tuple[str, bytes, dict[str, str], bool]
) -> Any:
    url, cuerpo, headers, transmitir_sin_longitud = solicitud
    if not transmitir_sin_longitud:
        return await client.post(url, content=cuerpo, headers=headers)

    async def cuerpo_en_stream() -> AsyncIterator[bytes]:
        yield cuerpo

    return await client.post(url, content=cuerpo_en_stream(), headers=headers)


class TestProp04RechazoSinMutacion:
    """PROP-04: toda familia inválida no cambia la fila sembrada ni refleja marcadores."""

    @staticmethod
    async def _sembrar(client: AsyncClient, marcador: str) -> None:
        respuesta = await client.post(
            "/personas",
            json=_payload_valido(
                f"Semilla{marcador}", "Inicial", ("DNI", "23456789"), date(1990, 1, 1), None
            ),
        )
        assert respuesta.status_code == 201

    @pytest.mark.prop("FEAT-000:PROP-04")
    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.req("FEAT-000:REQ-01.6")
    @pytest.mark.req("FEAT-000:REQ-01.7")
    @given(marcador=_marcador(), mutacion=_mutaciones_invalidas())
    @example(marcador="MRK-REFLEXION-CERO", mutacion=("tipo_equivocado", ("nombre", 0)))
    @pytest.mark.asyncio
    async def test_familias_invalidas_no_mutan_ni_reflejan(
        self, marcador: str, mutacion: tuple[str, Any]
    ) -> None:
        solicitud = _solicitud_invalida(marcador, mutacion)
        _, cuerpo, _, _ = solicitud
        familia, _ = mutacion
        if not familia.startswith("413_"):
            assert len(cuerpo) <= 8192
        estado, codigo = (
            (413, "CUERPO_DEMASIADO_GRANDE")
            if familia.startswith("413_")
            else (422, "ENTRADA_INVALIDA")
        )
        async with _cliente(date(2024, 1, 1)) as (client, app):
            await self._sembrar(client, marcador)
            response = await _enviar_solicitud(client, solicitud)
            _assert_problem(response, estado, codigo, marcador)
            _assert_no_refleja_valores(response, _valores_invalidos(mutacion, solicitud))
            assert _cantidad_personas(app) == 1


class _CapturaRaiz(logging.Handler):
    def __init__(self) -> None:
        super().__init__(level=logging.DEBUG)
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


def _texto_registro(record: logging.LogRecord) -> str:
    formatter = logging.Formatter("%(message)s")
    extras = {
        clave: valor
        for clave, valor in record.__dict__.items()
        if clave not in logging.LogRecord(None, 0, "", 0, "", (), None).__dict__
    }
    return " ".join((formatter.format(record), repr(record.args), repr(extras)))


@st.composite
def _caso_menor(st_draw: st.DrawFn) -> tuple[date, date]:
    hoy = st_draw(_hoy())
    nacimiento = st_draw(
        st.dates(min_value=date(hoy.year - 17, 1, 1), max_value=date(9999, 12, 31))
    )
    return hoy, nacimiento


class TestProp05DatosPersonalesFueraLogs:
    """PROP-05: ningún log ni respuesta de error revela Datos de la Persona."""

    @pytest.mark.prop("FEAT-000:PROP-05")
    @pytest.mark.req("FEAT-000:REQ-01.8")
    @pytest.mark.req("FEAT-000:REQ-01.9")
    @pytest.mark.req("FEAT-000:REQ-01.10")
    @given(
        marcador=_marcador(),
        marcador_query=_marcador(),
        documento=_documento(),
        caso_menor=_caso_menor(),
        mutacion=_mutaciones_invalidas(),
    )
    @pytest.mark.asyncio
    async def test_datos_personales_fuera_de_logs_y_errores(
        self,
        marcador: str,
        marcador_query: str,
        documento: tuple[str, str],
        caso_menor: tuple[date, date],
        mutacion: tuple[str, Any],
    ) -> None:
        hoy, nacimiento_menor = caso_menor
        nombre = f"Nombre{marcador}"
        apellido = f"Apellido{marcador}"
        email = f"{marcador}@example.test"
        nacimiento = date(1900, 1, 1)
        payload = _payload_valido(nombre, apellido, documento, nacimiento, email)
        documento_menor = ("PASAPORTE", "ABC123") if documento[0] == "DNI" else ("DNI", "34567890")
        datos_persona = (
            nombre,
            apellido,
            documento[1],
            nacimiento.isoformat(),
            email,
            documento_menor[1],
            nacimiento_menor.isoformat(),
            marcador,
        )
        raiz = logging.getLogger()
        nivel_anterior = raiz.level
        captura = _CapturaRaiz()
        raiz.setLevel(logging.DEBUG)
        raiz.addHandler(captura)
        try:
            async with _cliente(hoy) as (client, _app):
                valido = await client.post("/personas", json=payload)
                assert valido.status_code == 201
                duplicado = await client.post("/personas", json=payload)
                menor = await client.post(
                    "/personas",
                    json=_payload_valido(
                        nombre, apellido, documento_menor, nacimiento_menor, email
                    ),
                )
                invalido = await _enviar_solicitud(
                    client, _solicitud_invalida(marcador, mutacion, marcador_query)
                )
                sobredimensionado = await _enviar_solicitud(
                    client, _solicitud_invalida(marcador, ("413_falso", None))
                )
            familia, _ = mutacion
            estado_invalido, codigo_invalido = (
                (413, "CUERPO_DEMASIADO_GRANDE")
                if familia.startswith("413_")
                else (422, "ENTRADA_INVALIDA")
            )
            for response, status, code in (
                (duplicado, 409, "DOCUMENTO_DUPLICADO"),
                (menor, 422, "ENTRADA_INVALIDA"),
                (invalido, estado_invalido, codigo_invalido),
                (sobredimensionado, 413, "CUERPO_DEMASIADO_GRANDE"),
            ):
                assert response.status_code == status
                assert response.json()["code"] == code
                for valor in datos_persona:
                    assert valor not in response.text
                    assert all(valor not in encabezado for encabezado in response.headers.values())
            for record in captura.records:
                texto = _texto_registro(record)
                for valor in datos_persona:
                    assert valor not in texto
            for logger_nombre, logger_objeto in logging.Logger.manager.loggerDict.items():
                if logger_nombre == "alta_personas" or logger_nombre.startswith("alta_personas."):
                    assert isinstance(logger_objeto, logging.Logger)
                    assert logger_objeto.propagate
                    assert logger_objeto.handlers == []
        finally:
            raiz.removeHandler(captura)
            raiz.setLevel(nivel_anterior)
