# Spec: FEAT-000 | Req: REQ-01.1-REQ-01.10 | Property: PROP-01 to PROP-05
"""Property evidence for Persona Alta through the real application factory."""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime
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
    year = hoy.year - 18
    try:
        return date(year, hoy.month, hoy.day)
    except ValueError:
        return date(year, 3, 1)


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


class TestProp02UnicidadDocumento:
    """PROP-02: un modelo de primera escritura determina 201 o 409."""

    @pytest.mark.prop("FEAT-000:PROP-02")
    @pytest.mark.req("FEAT-000:REQ-01.3")
    @pytest.mark.req("FEAT-000:REQ-01.4")
    @given(
        hoy=_hoy(),
        documentos=st.lists(_documento(), min_size=1, max_size=4, unique=True),
        indices=st.lists(st.integers(min_value=0, max_value=3), min_size=1, max_size=20),
        nombres=st.lists(_texto_persona(), min_size=20, max_size=20),
        apellidos=st.lists(_texto_persona(), min_size=20, max_size=20),
        emails=st.lists(_email(), min_size=20, max_size=20),
    )
    @example(
        hoy=date(2024, 1, 1),
        documentos=[("DNI", "12345678"), ("PASAPORTE", "12345678")],
        indices=[0, 1, 0, 1],
        nombres=["Nombre"] * 20,
        apellidos=["Apellido"] * 20,
        emails=[None] * 20,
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
    ) -> None:
        nacimiento = date(1900, 1, 1)
        secuencia = [indice % len(documentos) for indice in indices]
        primeras: dict[tuple[str, str], dict[str, Any]] = {}
        async with _cliente(hoy) as (client, app):
            for posicion, indice in enumerate(secuencia):
                documento = documentos[indice]
                payload = _payload_valido(
                    nombres[posicion], apellidos[posicion], documento, nacimiento, emails[posicion]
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


class TestProp03MayoriaEdad:
    """PROP-03: el umbral independiente determina la respuesta y persistencia."""

    @pytest.mark.prop("FEAT-000:PROP-03")
    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.req("FEAT-000:REQ-01.6")
    @given(
        hoy=_hoy(),
        nacimiento=st.dates(min_value=date(1900, 1, 1), max_value=date(9999, 12, 31)),
        documento=_documento(),
    )
    @example(hoy=date(2023, 2, 28), nacimiento=date(2004, 2, 29), documento=("DNI", "12345678"))
    @example(hoy=date(2023, 3, 1), nacimiento=date(2004, 2, 29), documento=("DNI", "12345678"))
    @example(hoy=date(2024, 1, 15), nacimiento=date(2006, 1, 15), documento=("DNI", "12345678"))
    @example(hoy=date(2024, 1, 15), nacimiento=date(2006, 1, 16), documento=("DNI", "12345678"))
    @example(hoy=date(2100, 12, 31), nacimiento=date(9999, 12, 31), documento=("DNI", "12345678"))
    @pytest.mark.asyncio
    async def test_umbral_de_mayoria_de_edad(
        self, hoy: date, nacimiento: date, documento: tuple[str, str]
    ) -> None:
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
    @given(
        marcador=_marcador(),
        familia=st.sampled_from(
            ["extra", "missing", "tipo", "texto", "documento", "fecha", "email"]
        ),
    )
    @example(marcador="MRKexample", familia="tipo")
    @pytest.mark.asyncio
    async def test_familias_de_campos_invalidos(self, marcador: str, familia: str) -> None:
        payload = _payload_valido(
            f"Nombre{marcador}",
            f"Apellido{marcador}",
            ("DNI", "34567890"),
            date(1990, 1, 1),
            f"{marcador}@example.test",
        )
        if familia == "extra":
            payload[f"extra{marcador}"] = marcador
        elif familia == "missing":
            del payload["nombre"]
        elif familia == "tipo":
            payload["nombre"] = [marcador]
        elif familia == "texto":
            payload["apellido"] = f"\x00{marcador}"
        elif familia == "documento":
            payload["tipo_documento"] = "dni"
            payload["numero_documento"] = f"{marcador}\n"
        elif familia == "fecha":
            payload["fecha_nacimiento"] = "1899-02-30"
        else:
            payload["email"] = f"{marcador} sin-arroba"
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        assert len(raw) <= 8192
        async with _cliente(date(2024, 1, 1)) as (client, app):
            await self._sembrar(client, marcador)
            response = await client.post(
                "/personas", content=raw, headers={"Content-Type": "application/json"}
            )
            _assert_problem(response, 422, "ENTRADA_INVALIDA", marcador)
            assert _cantidad_personas(app) == 1

    @pytest.mark.prop("FEAT-000:PROP-04")
    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.req("FEAT-000:REQ-01.6")
    @pytest.mark.req("FEAT-000:REQ-01.7")
    @given(
        marcador=_marcador(),
        familia=st.sampled_from(["duplicada", "no_objeto", "no_json", "content_type", "query"]),
    )
    @pytest.mark.asyncio
    async def test_json_y_protocolo_invalidos(self, marcador: str, familia: str) -> None:
        async with _cliente(date(2024, 1, 1)) as (client, app):
            await self._sembrar(client, marcador)
            if familia == "duplicada":
                contenido = (
                    f'{{"nombre":"Nombre{marcador}","nombre":"Otro{marcador}",'
                    '"apellido":"Apellido","tipo_documento":"DNI",'
                    '"numero_documento":"34567890","fecha_nacimiento":"1990-01-01"}'
                ).encode()
                response = await client.post(
                    "/personas", content=contenido, headers={"Content-Type": "application/json"}
                )
            elif familia == "no_objeto":
                response = await client.post(
                    "/personas",
                    content=json.dumps([marcador]).encode(),
                    headers={"Content-Type": "application/json"},
                )
            elif familia == "no_json":
                response = await client.post(
                    "/personas",
                    content=f"not-json-{marcador}".encode(),
                    headers={"Content-Type": "application/json"},
                )
            elif familia == "content_type":
                response = await client.post(
                    "/personas",
                    content=f"{marcador}".encode(),
                    headers={"Content-Type": "text/plain"},
                )
            else:
                response = await client.post(
                    f"/personas?marcador={marcador}",
                    json=_payload_valido(
                        "Nombre", "Apellido", ("DNI", "34567890"), date(1990, 1, 1), None
                    ),
                )
            _assert_problem(response, 422, "ENTRADA_INVALIDA", marcador)
            assert _cantidad_personas(app) == 1

    @pytest.mark.prop("FEAT-000:PROP-04")
    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.req("FEAT-000:REQ-01.6")
    @pytest.mark.req("FEAT-000:REQ-01.7")
    @given(marcador=_marcador(), declarada=st.booleans())
    @pytest.mark.asyncio
    async def test_cuerpo_413_no_refleja_ni_persiste(self, marcador: str, declarada: bool) -> None:
        cuerpo = (f"{marcador}:" + "x" * 8193).encode()
        async with _cliente(date(2024, 1, 1)) as (client, app):
            await self._sembrar(client, marcador)
            headers = {"Content-Type": "application/json"}
            if declarada:
                headers["Content-Length"] = str(len(cuerpo))
            else:
                headers["Content-Length"] = "0"
            response = await client.post("/personas", content=cuerpo, headers=headers)
            _assert_problem(response, 413, "CUERPO_DEMASIADO_GRANDE", marcador)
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


class TestProp05DatosPersonalesFueraLogs:
    """PROP-05: ningún log ni respuesta de error revela Datos de la Persona."""

    @pytest.mark.prop("FEAT-000:PROP-05")
    @pytest.mark.req("FEAT-000:REQ-01.8")
    @pytest.mark.req("FEAT-000:REQ-01.9")
    @pytest.mark.req("FEAT-000:REQ-01.10")
    @given(marcador=_marcador(), documento=_documento())
    @pytest.mark.asyncio
    async def test_datos_personales_fuera_de_logs_y_errores(
        self, marcador: str, documento: tuple[str, str]
    ) -> None:
        nombre = f"Nombre{marcador}"
        apellido = f"Apellido{marcador}"
        email = f"{marcador}@example.test"
        nacimiento = date(1990, 1, 1)
        payload = _payload_valido(nombre, apellido, documento, nacimiento, email)
        datos_persona = (nombre, apellido, documento[1], nacimiento.isoformat(), email, marcador)
        raiz = logging.getLogger()
        nivel_anterior = raiz.level
        captura = _CapturaRaiz()
        raiz.setLevel(logging.DEBUG)
        raiz.addHandler(captura)
        try:
            async with _cliente(date(2024, 1, 1)) as (client, _app):
                valido = await client.post("/personas", json=payload)
                assert valido.status_code == 201
                duplicado = await client.post("/personas", json=payload)
                menor = await client.post(
                    "/personas",
                    json=_payload_valido(
                        nombre, apellido, ("DNI", "34567890"), date(2010, 1, 1), email
                    ),
                )
                invalido = await client.post(
                    "/personas",
                    content=json.dumps({**payload, f"extra{marcador}": marcador}).encode(),
                    headers={"Content-Type": "application/json"},
                )
                sobredimensionado = await client.post(
                    "/personas",
                    content=(f"{marcador}:" + "x" * 8193).encode(),
                    headers={"Content-Type": "application/json", "Content-Length": "0"},
                )
            for response, status, code in (
                (duplicado, 409, "DOCUMENTO_DUPLICADO"),
                (menor, 422, "ENTRADA_INVALIDA"),
                (invalido, 422, "ENTRADA_INVALIDA"),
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
