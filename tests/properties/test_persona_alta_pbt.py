# Spec: FEAT-000 | Req: REQ-01.1-REQ-01.10 | Property: PROP-01 to PROP-05
"""Property evidence for Persona Alta through the real application factory."""

from __future__ import annotations

import json
import logging
import re
import secrets
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from uuid import UUID

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from hypothesis import assume, example, given
from hypothesis import strategies as st
from pydantic import SecretStr
from sqlalchemy import func, select

from alta_personas.app import crear_app
from alta_personas.modules.personas.infrastructure.tabla_personas import personas
from alta_personas.shared.db import metadata
from alta_personas.shared.settings import Settings


class ClockFijo:
    """Reloj UTC inyectable para cada ejemplo: devuelve el instante recibido."""

    def __init__(self, instante: datetime | date) -> None:
        if isinstance(instante, datetime):
            self._instante = instante
        else:
            self._instante = datetime.combine(instante, time.min, tzinfo=UTC)

    def now(self) -> datetime:
        return self._instante


@asynccontextmanager
async def _cliente(hoy: datetime | date) -> AsyncIterator[tuple[AsyncClient, FastAPI]]:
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


# Blancos según str.isspace(), en todo Unicode (requirements.md §1.1).
_BLANCOS = "".join(c for c in map(chr, range(sys.maxunicode + 1)) if c.isspace())
_RE_DNI = re.compile(r"[1-9][0-9]{6,7}")
_RE_PASAPORTE = re.compile(r"[A-Z0-9]{6,9}")
_RE_FECHA = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_RE_EMAIL = re.compile(r"\A[^@\s]+@[^@\s]+\Z")
_MAX_CUERPO = 8192


def _texto_persona() -> st.SearchStrategy[str]:
    """PROP-01: st.text de 1 a 100 code points sin C*, filtrando los solo blancos."""
    return st.text(
        alphabet=st.characters(exclude_categories=("C",)), min_size=1, max_size=100
    ).filter(lambda texto: not texto.isspace())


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
    """Pool de 1 a 4 Documentos; con 2 o más incluye un número compartido por DNI y PASAPORTE."""
    tamano = st_draw(st.integers(min_value=1, max_value=4), label="tamano-pool")
    if tamano == 1:
        return [st_draw(_documento())]
    numero_compartido = st_draw(_dni())
    compartidos = [("DNI", numero_compartido), ("PASAPORTE", numero_compartido)]
    adicionales = st_draw(
        st.lists(
            _documento().filter(lambda documento: documento not in compartidos),
            min_size=tamano - 2,
            max_size=tamano - 2,
            unique=True,
        )
    )
    return [*compartidos, *adicionales]


def _caracter_email() -> st.SearchStrategy[str]:
    """Cualquier code point codificable en UTF-8 que no sea `@` ni blanco (`\\s`)."""
    return st.characters(exclude_categories=("Cs",), exclude_characters="@" + _BLANCOS)


def _parte_email(min_size: int, max_size: int) -> st.SearchStrategy[str]:
    return st.text(alphabet=_caracter_email(), min_size=min_size, max_size=max_size)


def _email_valido() -> st.SearchStrategy[str]:
    """Email constructivo: partes de 1 a 126 code points y total de 3 a 254.

    Con partes de hasta 126 el total máximo es 253; la segunda rama genera el borde de 254
    code points que design.md §4 incluye en el rango total (una parte de 127).
    """
    partes = st.builds(
        lambda local, dominio: f"{local}@{dominio}", _parte_email(1, 126), _parte_email(1, 126)
    )
    borde_254 = st.one_of(
        st.builds(
            lambda local, dominio: f"{local}@{dominio}",
            _parte_email(127, 127),
            _parte_email(126, 126),
        ),
        st.builds(
            lambda local, dominio: f"{local}@{dominio}",
            _parte_email(126, 126),
            _parte_email(127, 127),
        ),
    )
    return st.one_of(partes, borde_254)


def _email() -> st.SearchStrategy[str | None]:
    return st.one_of(st.none(), _email_valido())


def _hoy() -> st.SearchStrategy[datetime]:
    """Hoy: instante UTC entre 1950-01-01 y 2100-12-31, sin proyección a otra zona."""
    return st.datetimes(
        min_value=datetime(1950, 1, 1),
        max_value=datetime(2100, 12, 31, 23, 59, 59, 999_999),
        timezones=st.just(UTC),
    )


def _marcador() -> st.SearchStrategy[str]:
    """M = "MRK" + secrets.token_hex(8) (design.md §4).

    No lo genera Hypothesis a propósito: sus bytes tienden a ceros y un marcador como
    `MRK0000000000000001` contiene Documentos generados como `000000`, lo que haría que el
    test confundiera una coincidencia con una fuga.
    """
    return st.builds(lambda _: f"MRK{secrets.token_hex(8)}", st.just(None))


@st.composite
def _caso_frontera_mayoria(st_draw: st.DrawFn) -> tuple[datetime, date]:
    """Fecha uniforme cerca del umbral independiente de mayoría de edad."""
    nacimiento = st_draw(st.dates(min_value=date(1933, 1, 1), max_value=date(2081, 12, 31)))
    umbral = _umbral_mayoria(nacimiento)
    assert umbral is not None
    dia = umbral + timedelta(days=st_draw(st.integers(min_value=-3, max_value=3)))
    hora = st_draw(st.times())
    return datetime.combine(dia, hora, tzinfo=UTC), nacimiento


def _caso_prop03() -> st.SearchStrategy[tuple[datetime, date]]:
    """Mezcla fechas uniformes con la frontera de mayoría de edad a ±3 días."""
    uniforme = st.tuples(_hoy(), st.dates(min_value=date(1900, 1, 1), max_value=date(9999, 12, 31)))
    return st.one_of(uniforme, _caso_frontera_mayoria())


def _fecha(hoy: datetime | date) -> date:
    """Hoy = fecha UTC del instante del Clock (requirements.md §1.1)."""
    return hoy.astimezone(UTC).date() if isinstance(hoy, datetime) else hoy


def _es_mayor(hoy: date, nacimiento: date) -> bool:
    umbral = _umbral_mayoria(nacimiento)
    return umbral is not None and hoy >= umbral


@st.composite
def _hoy_y_nacimiento_adulto(st_draw: st.DrawFn) -> tuple[datetime, date]:
    """Hoy (instante UTC) y una fecha_nacimiento de 1900-01-01 hasta Hoy menos 18 años."""
    hoy = st_draw(_hoy())
    nacimiento = st_draw(
        st.dates(min_value=date(1900, 1, 1), max_value=_maximo_nacimiento_adulto(_fecha(hoy)))
    )
    return hoy, nacimiento


def _json_bytes(valor: Any) -> bytes:
    """JSON en UTF-8; si hay surrogates sueltos se envían escapados (`\\udXXX`)."""
    try:
        return json.dumps(valor, ensure_ascii=False).encode()
    except UnicodeEncodeError:
        return json.dumps(valor).encode()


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
        caso=_hoy_y_nacimiento_adulto(),
        nombre=_texto_persona(),
        apellido=_texto_persona(),
        documento=_documento(),
        email=_email(),
    )
    @example(
        caso=(datetime(2024, 1, 15, 23, 59, 59, tzinfo=UTC), date(1900, 1, 1)),
        nombre=" Juan",
        apellido="Pérez ",
        documento=("PASAPORTE", "AB1234"),
        email="a" * 127 + "@" + "b" * 126,
    )
    @example(
        caso=(datetime(2024, 1, 15, 0, 0, tzinfo=UTC), date(2006, 1, 15)),
        nombre="\u3000x",
        apellido="Ñ" * 100,
        documento=("DNI", "1000000"),
        email="\x00@é",
    )
    @pytest.mark.asyncio
    async def test_alta_valida_ida_y_vuelta(
        self,
        caso: tuple[datetime, date],
        nombre: str,
        apellido: str,
        documento: tuple[str, str],
        email: str | None,
    ) -> None:
        hoy, nacimiento = caso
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
        hoy: datetime,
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
                st.dates(
                    min_value=date(1900, 1, 1), max_value=_maximo_nacimiento_adulto(_fecha(hoy))
                ),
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
        self, caso: tuple[datetime | date, date], documento: tuple[str, str]
    ) -> None:
        hoy, nacimiento = caso
        payload = _payload_valido("Nombre", "Apellido", documento, nacimiento, None)
        async with _cliente(hoy) as (client, app):
            response = await client.post("/personas", json=payload)
            if _es_mayor(_fecha(hoy), nacimiento):
                assert response.status_code == 201
                assert _cantidad_personas(app) == 1
            else:
                _assert_problem(response, 422, "ENTRADA_INVALIDA", "MRK-no-reflection")
                assert _cantidad_personas(app) == 0


_CLAVES = (
    "nombre",
    "apellido",
    "tipo_documento",
    "numero_documento",
    "fecha_nacimiento",
    "email",
)
_OBLIGATORIAS = _CLAVES[:5]
_MEDIA_TYPES_INVALIDOS = (
    "text/plain",
    "application/xml",
    "application/x-www-form-urlencoded",
    "multipart/form-data",
    "application/json-patch+json",
    "application/jsonx",
    "application/",
    ";charset=utf-8",
    "",
)
# application/json con parámetros que no son `token=token` (sin quoted-string, ver AGY-FUNC-004).
_CONTENT_TYPES_PARAMETRO_INVALIDO = (
    "application/json; charset",
    "application/json; =utf-8",
    "application/json; charset=utf 8",
    "application/json; @=x",
    "application/json; charset=utf-8; =",
)
# Valores de encabezado que el servidor fija: un valor inválido que coincide con ellos no es reflejo.
_ENCABEZADOS_FIJOS = {"content-length", "content-type"}


def _fecha_valida(texto: str) -> bool:
    """Predicado de `fecha_nacimiento` en requirements.md §1.1."""
    if not _RE_FECHA.fullmatch(texto):
        return False
    try:
        return date.fromisoformat(texto) >= date(1900, 1, 1)
    except ValueError:
        return False


def _content_type_admitido(valor: str) -> bool:
    """Oráculo conservador: el media type es application/json (sin importar mayúsculas).

    Todo lo que no cumple esto es inválido según §1.1; lo que lo cumple se excluye de la
    estrategia de texto libre aunque sus parámetros puedan ser inválidos (esos casos van fijos).
    """
    return valor.split(";", 1)[0].strip(" \t").lower() == "application/json"


def _texto_sin_surrogates(max_size: int) -> st.SearchStrategy[str]:
    return st.text(alphabet=st.characters(exclude_categories=("Cs",)), max_size=max_size)


def _texto_persona_invalido() -> st.SearchStrategy[str]:
    """`nombre`/`apellido` inválidos: vacío, solo blancos, 101-1000 code points o con un C*."""
    blancos = st.text(alphabet=_BLANCOS, min_size=1, max_size=100)
    largo = st.integers(min_value=101, max_value=1000).flatmap(
        lambda n: st.text(
            alphabet=st.characters(exclude_categories=("Cs",)), min_size=n, max_size=n
        )
    )
    control = st.builds(
        lambda antes, caracter, despues: f"{antes}{caracter}{despues}",
        _texto_sin_surrogates(99),
        st.characters(categories=("Cc", "Cf", "Cs", "Co", "Cn")),
        _texto_sin_surrogates(99),
    )
    return st.one_of(st.just(""), blancos, largo, control)


def _numero_invalido(tipo: str) -> st.SearchStrategy[str]:
    """`numero_documento` que no cumple el formato de su tipo (texto libre y casi válidos)."""
    formato = _RE_DNI if tipo == "DNI" else _RE_PASAPORTE
    digitos = st.text(alphabet="0123456789", min_size=1, max_size=15)
    alfanumerico = st.text(
        alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
        min_size=1,
        max_size=15,
    )
    casi_validos = st.one_of(
        digitos,
        alfanumerico,
        st.builds(
            lambda resto: f"0{resto}", st.text(alphabet="0123456789", min_size=6, max_size=7)
        ),
        st.builds(lambda valido: f"{valido}\n", _dni() if tipo == "DNI" else _pasaporte()),
        st.builds(lambda valido: f" {valido}", _dni() if tipo == "DNI" else _pasaporte()),
        st.builds(lambda valido: valido.lower(), _pasaporte()),
        st.text(alphabet="٠١٢٣٤٥٦٧٨٩０１２３４５６７８９", min_size=6, max_size=9),
    )
    return st.one_of(_texto_sin_surrogates(1000), casi_validos).filter(
        lambda texto: not formato.fullmatch(texto)
    )


def _fecha_invalida() -> st.SearchStrategy[str]:
    """`fecha_nacimiento` que no es una fecha válida de §1.1."""
    fecha_valida = st.dates(min_value=date(1900, 1, 1), max_value=date(9999, 12, 31)).map(
        date.isoformat
    )
    imposible = st.builds(
        lambda anio, mes, dia: f"{anio:04d}-{mes:02d}-{dia:02d}",
        st.integers(0, 9999),
        st.integers(0, 99),
        st.integers(0, 99),
    )
    return st.one_of(
        _texto_sin_surrogates(1000),
        imposible,
        st.dates(min_value=date(1, 1, 1), max_value=date(1899, 12, 31)).map(date.isoformat),
        st.builds(lambda valida: f"{valida}\n", fecha_valida),
        st.builds(
            lambda valida, extra: f"{valida}{extra}", fecha_valida, st.text(min_size=1, max_size=5)
        ),
        st.builds(lambda valida: valida.replace("-", "/"), fecha_valida),
        st.builds(
            lambda valida: valida.translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")), fecha_valida
        ),
    ).filter(lambda texto: not _fecha_valida(texto))


def _email_invalido() -> st.SearchStrategy[str]:
    """Email que no cumple la expresión de §1.1, o con su forma pero de 255 a 1000 code points."""
    sin_forma = st.one_of(
        _texto_sin_surrogates(1000),
        st.builds(
            lambda a, b, c: f"{a}@{b}@{c}",
            _parte_email(0, 20),
            _parte_email(0, 20),
            _parte_email(0, 20),
        ),
        st.builds(lambda a, b: f"{a}@{b}", _parte_email(0, 20), _parte_email(0, 20)),
        st.builds(
            lambda a, blanco, b: f"{a}{blanco}@{b}",
            _parte_email(0, 20),
            st.text(alphabet=_BLANCOS, min_size=1, max_size=3),
            _parte_email(1, 20),
        ),
        st.builds(lambda valido: f"{valido}\n", _email_valido()),
    ).filter(lambda texto: not _RE_EMAIL.fullmatch(texto))
    largo = st.integers(min_value=255, max_value=1000).flatmap(
        lambda total: st.integers(min_value=1, max_value=total - 2).flatmap(
            lambda local: st.builds(
                lambda a, b: f"{a}@{b}",
                _parte_email(local, local),
                _parte_email(total - 1 - local, total - 1 - local),
            )
        )
    )
    return st.one_of(sin_forma, largo)


def _mutaciones_invalidas() -> st.SearchStrategy[tuple[str, Any]]:
    """Genera cada familia inválida de PROP-04 (design.md §4) sin descartar ejemplos."""
    entero = st.integers(min_value=-(10**12), max_value=10**12).filter(lambda valor: valor != 422)
    tipo_equivocado = st.one_of(
        entero,
        st.floats(allow_nan=False, allow_infinity=False),
        st.booleans(),
        st.lists(entero, max_size=3),
        st.dictionaries(st.text(min_size=1, max_size=5), entero, max_size=3),
        st.none(),
    )
    content_type_invalido = st.one_of(
        st.sampled_from(_MEDIA_TYPES_INVALIDOS),
        st.sampled_from(_CONTENT_TYPES_PARAMETRO_INVALIDO),
        st.sampled_from(_MEDIA_TYPES_INVALIDOS[:-3]).map(str.upper),
        st.text(
            alphabet=st.characters(min_codepoint=0x20, max_codepoint=0x7E), max_size=300
        ).filter(lambda valor: not _content_type_admitido(valor)),
        st.integers(min_value=240, max_value=600).map(
            lambda largo: "application/json; a=" + "b" * largo
        ),
    )
    parametro_query = st.text(
        alphabet=st.characters(min_codepoint=0x21, max_codepoint=0x7E, exclude_characters="&=#%+"),
        min_size=1,
        max_size=20,
    )
    return st.one_of(
        st.just(("extra", None)),
        st.tuples(st.just("missing"), st.sampled_from(_OBLIGATORIAS)),
        st.tuples(st.just("tipo_equivocado"), st.tuples(st.sampled_from(_CLAVES), tipo_equivocado)),
        st.tuples(
            st.just("texto"),
            st.tuples(st.sampled_from(["nombre", "apellido"]), _texto_persona_invalido()),
        ),
        st.tuples(
            st.just("tipo_documento"),
            _texto_sin_surrogates(1000).filter(lambda texto: texto not in {"DNI", "PASAPORTE"}),
        ),
        st.sampled_from(["DNI", "PASAPORTE"]).flatmap(
            lambda tipo: st.tuples(
                st.just("numero_documento"), st.tuples(st.just(tipo), _numero_invalido(tipo))
            )
        ),
        st.tuples(st.just("fecha"), _fecha_invalida()),
        st.tuples(st.just("email"), _email_invalido()),
        st.tuples(st.just("claves_duplicadas"), st.sampled_from(_CLAVES)),
        st.tuples(
            st.just("no_objeto"),
            st.one_of(
                st.lists(st.text(max_size=20), max_size=3),
                st.text(max_size=100),
                entero,
                st.floats(allow_nan=False, allow_infinity=False),
            ),
        ),
        st.tuples(st.just("no_json"), st.sampled_from(["texto", "truncado", "utf16", "anidado"])),
        st.just(("content_type_ausente", None)),
        st.tuples(st.just("content_type"), content_type_invalido),
        st.tuples(st.just("query"), st.tuples(st.booleans(), parametro_query)),
        st.tuples(
            st.just("413_declarado"),
            st.tuples(st.integers(8193, 10**9), st.integers(0, 20_000)),
        ),
        st.tuples(st.just("413_falso"), st.tuples(st.integers(0, 8192), st.integers(8193, 20_000))),
        st.tuples(st.just("413_sin_declarar"), st.integers(8193, 20_000)),
    )


def _valores_invalidos(
    mutacion: tuple[str, Any], solicitud: tuple[str, bytes, dict[str, str], bool]
) -> tuple[Any, ...]:
    """Extrae los valores inválidos exactos que realmente se enviaron."""
    familia, valor = mutacion
    _, cuerpo, headers, _ = solicitud
    if familia == "content_type":
        return (headers["Content-Type"],)
    if familia in {"no_json", "413_declarado", "413_falso", "413_sin_declarar", "query"}:
        return ()
    if familia == "claves_duplicadas":
        return ()
    enviado = json.loads(cuerpo)
    if familia in {"tipo_equivocado", "texto"}:
        return (enviado[valor[0]],)
    if familia in {"tipo_documento", "fecha", "email", "numero_documento"}:
        campo = {
            "tipo_documento": "tipo_documento",
            "fecha": "fecha_nacimiento",
            "email": "email",
            "numero_documento": "numero_documento",
        }[familia]
        return (enviado[campo],)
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


# Textos fijos de design.md §5: su igualdad con un valor enviado no es reflejo.
_PROBLEMAS_FIJOS = {
    422: {
        "type": "about:blank",
        "title": "Entrada inválida.",
        "status": 422,
        "detail": "La entrada no es válida.",
        "code": "ENTRADA_INVALIDA",
    },
    413: {
        "type": "about:blank",
        "title": "Cuerpo demasiado grande.",
        "status": 413,
        "detail": "El cuerpo excede el tamaño permitido.",
        "code": "CUERPO_DEMASIADO_GRANDE",
    },
}


def _assert_no_refleja_valores(response: Any, valores: tuple[Any, ...]) -> None:
    contenido = response.json()
    # El cuerpo es exactamente el ProblemDetails fijo más el correlation_id generado.
    assert {k: v for k, v in contenido.items() if k != "correlation_id"} == _PROBLEMAS_FIJOS[
        response.status_code
    ]
    variable = {"correlation_id": contenido["correlation_id"]}
    for valor in valores:
        assert not _contiene_valor(valor, variable)
        for hoja in _valores_hoja(valor):
            assert not _contiene_valor(hoja, variable)
            if isinstance(hoja, str) and hoja:
                assert all(
                    hoja != encabezado
                    for nombre, encabezado in response.headers.items()
                    if nombre.lower() not in _ENCABEZADOS_FIJOS
                )


def _base_prop04(marcador: str) -> dict[str, Any]:
    return _payload_valido(
        f"Nombre{marcador}",
        f"Apellido{marcador}",
        ("DNI", "34567890"),
        date(1990, 1, 1),
        f"{marcador}@example.test",
    )


def _cuerpo_de(tamano: int, marcador: str) -> bytes:
    prefijo = f"{marcador}:".encode()
    return prefijo + b"x" * max(0, tamano - len(prefijo))


def _solicitud_invalida(
    marcador: str,
    mutacion: tuple[str, Any],
    marcador_query: str | None = None,
    base: dict[str, Any] | None = None,
) -> tuple[str, bytes, dict[str, str], bool]:
    """Construye una solicitud de PROP-04 a partir de una Entrada válida con marcadores.

    El valor inválido se envía exacto (sin sufijos), para no estrechar su familia: el marcador
    queda en el encabezado `X-Marcador`, en los campos que la mutación no toca, en la clave extra,
    en la query o en el cuerpo crudo, según la familia.
    """
    familia, valor = mutacion
    payload = dict(base) if base is not None else _base_prop04(marcador)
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
        payload[campo] = texto
    elif familia == "tipo_documento":
        payload["tipo_documento"] = valor
    elif familia == "numero_documento":
        tipo, numero = valor
        payload["tipo_documento"] = tipo
        payload["numero_documento"] = numero
    elif familia == "fecha":
        payload["fecha_nacimiento"] = valor
    elif familia == "email":
        payload["email"] = valor
    elif familia == "claves_duplicadas":
        pares = [f"{json.dumps(clave)}:{json.dumps(dato)}" for clave, dato in payload.items()]
        repetida = json.dumps(f"Otro{marcador}")
        pares.append(f"{json.dumps(valor)}:{repetida}")
        return url, ("{" + ",".join(pares) + "}").encode(), headers, transmitir_sin_longitud
    elif familia == "no_objeto":
        if isinstance(valor, list):
            valor = [*valor, marcador]
        elif isinstance(valor, str):
            valor = f"{valor}{marcador}"
        return url, _json_bytes(valor), headers, transmitir_sin_longitud
    elif familia == "no_json":
        cuerpos = {
            "texto": f"no-json-{marcador}".encode(),
            "truncado": _json_bytes(payload)[:-1],
            "utf16": json.dumps(payload, ensure_ascii=False).encode("utf-16"),
            "anidado": ("[" * 3000 + json.dumps(marcador) + "]" * 3000).encode(),
        }
        return url, cuerpos[valor], headers, transmitir_sin_longitud
    elif familia == "content_type_ausente":
        return url, _json_bytes(payload), {"X-Marcador": marcador}, False
    elif familia == "content_type":
        headers["Content-Type"] = valor
    elif familia == "query":
        marcador_url = marcador_query or marcador
        en_nombre, otro = valor
        nombre, dato = (marcador_url, otro) if en_nombre else (otro, marcador_url)
        url = f"/personas?{nombre}={dato}"
    elif familia == "413_declarado":
        declarado, tamano = valor
        cuerpo = _cuerpo_de(tamano, marcador)
        headers["Content-Length"] = str(declarado)
        return url, cuerpo, headers, transmitir_sin_longitud
    elif familia == "413_falso":
        declarado, tamano = valor
        headers["Content-Length"] = str(declarado)
        return url, _cuerpo_de(tamano, marcador), headers, transmitir_sin_longitud
    elif familia == "413_sin_declarar":
        return url, _cuerpo_de(valor, marcador), headers, True

    return url, _json_bytes(payload), headers, transmitir_sin_longitud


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
    @example(marcador="MRK-EJEMPLO-DNI", mutacion=("tipo_documento", "dni"))
    @example(marcador="MRK-EJEMPLO-SALTO", mutacion=("numero_documento", ("DNI", "12345678\n")))
    @example(marcador="MRK-EJEMPLO-VACIO", mutacion=("texto", ("nombre", "")))
    @example(marcador="MRK-EJEMPLO-BLANCOS", mutacion=("texto", ("apellido", " \u3000\t")))
    @example(marcador="MRK-EJEMPLO-SURROGATE", mutacion=("texto", ("nombre", "Ana\ud800")))
    @example(marcador="MRK-EJEMPLO-FECHA", mutacion=("fecha", "1990-01-01\n"))
    @example(marcador="MRK-EJEMPLO-EMAIL", mutacion=("email", "a b@c"))
    @example(marcador="MRK-EJEMPLO-SURROGATE-EMAIL", mutacion=("email", "\ud800@example.test"))
    @example(marcador="MRK-EJEMPLO-ANIDADO", mutacion=("no_json", "anidado"))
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
def _caso_menor(st_draw: st.DrawFn) -> tuple[datetime | date, date]:
    """Menor de edad generado como en PROP-03: los casos de su estrategia que dan 422."""
    hoy, nacimiento = st_draw(
        _caso_prop03().filter(lambda caso: not _es_mayor(_fecha(caso[0]), caso[1]))
    )
    return hoy, nacimiento


def _con_marcador(texto: str, marcador: str, maximo: int) -> str:
    """Inserta el marcador en un texto generado sin pasar `maximo` code points."""
    recorte = texto[: maximo - len(marcador)]
    mitad = len(recorte) // 2
    return f"{recorte[:mitad]}{marcador}{recorte[mitad:]}"


@st.composite
def _persona_marcada(st_draw: st.DrawFn, marcador: str) -> dict[str, Any]:
    """Alta válida generada como en PROP-01 cuyos nombre, apellido y email llevan el marcador."""
    nombre = _con_marcador(st_draw(_texto_persona(), label="nombre"), marcador, 100)
    apellido = _con_marcador(st_draw(_texto_persona(), label="apellido"), marcador, 100)
    local = _con_marcador(st_draw(_parte_email(1, 126), label="email-local"), marcador, 126)
    dominio = st_draw(_parte_email(1, 126), label="email-dominio")
    documento = st_draw(_documento(), label="documento")
    return {
        "nombre": nombre,
        "apellido": apellido,
        "documento": documento,
        "email": f"{local}@{dominio}",
    }


class TestProp05DatosPersonalesFueraLogs:
    """PROP-05: ningún log ni respuesta de error revela Datos de la Persona."""

    @pytest.mark.prop("FEAT-000:PROP-05")
    @pytest.mark.req("FEAT-000:REQ-01.8")
    @pytest.mark.req("FEAT-000:REQ-01.9")
    @pytest.mark.req("FEAT-000:REQ-01.10")
    @given(
        marcador=_marcador(),
        marcador_query=_marcador(),
        caso_menor=_caso_menor(),
        mutacion=_mutaciones_invalidas(),
        data=st.data(),
    )
    @pytest.mark.asyncio
    async def test_datos_personales_fuera_de_logs_y_errores(
        self,
        marcador: str,
        marcador_query: str,
        caso_menor: tuple[datetime | date, date],
        mutacion: tuple[str, Any],
        data: st.DataObject,
    ) -> None:
        assume(marcador != marcador_query)
        hoy, nacimiento_menor = caso_menor
        persona = data.draw(_persona_marcada(marcador), label="persona")
        nacimiento = data.draw(
            st.dates(min_value=date(1900, 1, 1), max_value=_maximo_nacimiento_adulto(_fecha(hoy))),
            label="nacimiento-adulto",
        )
        documento = persona["documento"]
        documento_menor = data.draw(
            _documento().filter(lambda otro: otro != documento), label="documento-menor"
        )
        payload = _payload_valido(
            persona["nombre"], persona["apellido"], documento, nacimiento, persona["email"]
        )
        datos_persona = (
            persona["nombre"],
            persona["apellido"],
            documento[1],
            nacimiento.isoformat(),
            persona["email"],
            documento_menor[1],
            nacimiento_menor.isoformat(),
            marcador,
        )
        solicitud_invalida = _solicitud_invalida(marcador, mutacion, marcador_query, base=payload)
        # El cliente httpx del test registra la URL que envía. Un texto de query generado que
        # contiene por azar un Dato de la Persona (p. ej. "000000") no es una fuga del Sistema.
        assume(all(valor not in solicitud_invalida[0] for valor in datos_persona))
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
                        persona["nombre"],
                        persona["apellido"],
                        documento_menor,
                        nacimiento_menor,
                        persona["email"],
                    ),
                )
                invalido = await _enviar_solicitud(client, solicitud_invalida)
                sobredimensionado = await _enviar_solicitud(
                    client,
                    _solicitud_invalida(marcador, ("413_falso", (0, 8193)), base=payload),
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
