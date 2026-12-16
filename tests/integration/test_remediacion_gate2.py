# Spec: FEAT-000 | Req: REQ-01.1, REQ-01.4, REQ-01.5, REQ-01.6, REQ-01.8, REQ-01.11 | Remediación Gate 2
"""Reproducciones de los hallazgos del Gate 2 intento 5 (GATE2-ATTEMPT5-*)."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator
from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import select
from starlette.types import Message

from alta_personas.app import crear_app
from alta_personas.modules.personas.infrastructure.tabla_personas import personas
from alta_personas.shared.settings import Settings

_PAYLOAD = {
    "nombre": "Nombre",
    "apellido": "Apellido",
    "tipo_documento": "DNI",
    "numero_documento": "30123456",
    "fecha_nacimiento": "1990-05-17",
}


class ClockFijo:
    """Reloj UTC fijo para los tests."""

    def __init__(self, hoy: date) -> None:
        self._hoy = hoy

    def now(self) -> datetime:
        return datetime.combine(self._hoy, datetime.min.time(), tzinfo=UTC)


@pytest.fixture
def client() -> Iterator[TestClient]:
    app = crear_app(Settings(database_url=SecretStr("sqlite://")), ClockFijo(date(2024, 1, 15)))
    with TestClient(app) as test_client:
        yield test_client


def _filas(client: TestClient) -> list[dict[str, Any]]:
    app: Any = client.app
    with app.state.sessionmaker() as session:
        return [dict(fila) for fila in session.execute(select(personas)).mappings()]


def _assert_422(response: Any) -> None:
    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == "ENTRADA_INVALIDA"


class _Captura(logging.Handler):
    def __init__(self) -> None:
        super().__init__(level=logging.DEBUG)
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


class TestErrorInternoNoLlegaAlServidorASGI:
    """GATE2-ATTEMPT5-AGY-SEC-001: el 500 no se relanza hacia el servidor ASGI."""

    @pytest.mark.req("FEAT-000:REQ-01.8")
    @pytest.mark.req("FEAT-000:REQ-01.11")
    @pytest.mark.asyncio
    async def test_falla_inesperada_no_se_relanza_ni_registra_traceback(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from alta_personas.modules.personas.infrastructure.repositorio_sql import (
            RepositorioPersonasSQL,
        )

        def agregar_falla(_: RepositorioPersonasSQL, __: object) -> None:
            raise RuntimeError("detalle-interno-MRKsec001")

        monkeypatch.setattr(RepositorioPersonasSQL, "agregar", agregar_falla)
        app = crear_app(Settings(database_url=SecretStr("sqlite://")), ClockFijo(date(2024, 1, 15)))
        cuerpo = json.dumps({**_PAYLOAD, "nombre": "NombreMRKsec001"}).encode()
        enviados: list[Message] = []
        pendiente = [{"type": "http.request", "body": cuerpo, "more_body": False}]

        async def receive() -> Message:
            return pendiente.pop() if pendiente else {"type": "http.disconnect"}

        async def send(message: Message) -> None:
            enviados.append(message)

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/personas",
            "raw_path": b"/personas",
            "query_string": b"",
            "root_path": "",
            "headers": [
                (b"host", b"test"),
                (b"content-type", b"application/json"),
                (b"content-length", str(len(cuerpo)).encode()),
            ],
            "client": ("127.0.0.1", 1),
            "server": ("test", 80),
        }
        raiz = logging.getLogger()
        captura = _Captura()
        nivel = raiz.level
        raiz.setLevel(logging.DEBUG)
        raiz.addHandler(captura)
        try:
            # Lo que hace Uvicorn: si la app relanza, registra el traceback en uvicorn.error.
            await app(scope, receive, send)
        finally:
            raiz.removeHandler(captura)
            raiz.setLevel(nivel)

        inicio = next(m for m in enviados if m["type"] == "http.response.start")
        assert inicio["status"] == 500
        cuerpo_respuesta = b"".join(
            m.get("body", b"") for m in enviados if m["type"] == "http.response.body"
        )
        problema = json.loads(cuerpo_respuesta)
        assert problema["code"] == "ERROR_INTERNO"
        encabezados = {k.decode().lower(): v.decode() for k, v in inicio["headers"]}
        assert encabezados["x-correlation-id"] == problema["correlation_id"]
        assert all(record.exc_info is None for record in captura.records)
        for record in captura.records:
            texto = f"{record.getMessage()} {record.__dict__}"
            assert "detalle-interno-MRKsec001" not in texto
            assert "NombreMRKsec001" not in texto
        errores = [r for r in captura.records if r.getMessage() == "Error interno"]
        assert len(errores) == 1
        assert getattr(errores[0], "exc_class", None) == "RuntimeError"
        assert getattr(errores[0], "correlation_id", None) == problema["correlation_id"]


class TestContentTypeConQuotedString:
    """GATE2-ATTEMPT5-AGY-FUNC-001 / GK-TRACE-001: parámetros HTTP válidos se ignoran."""

    @pytest.mark.req("FEAT-000:REQ-01.1")
    @pytest.mark.parametrize(
        "content_type",
        [
            'application/json; charset="utf-8"',
            'application/json;charset="utf-8"',
            'application/json; charset="utf-8"; version="1"',
            'application/json; a="b;c"',
            'application/json; a="con \\"comillas\\" escapadas"',
            'application/json; a=""',
            "APPLICATION/JSON ; charset=UTF-8",
        ],
    )
    def test_parametros_validos_responden_201(self, client: TestClient, content_type: str) -> None:
        response = client.post(
            "/personas", content=json.dumps(_PAYLOAD), headers={"Content-Type": content_type}
        )
        assert response.status_code == 201
        assert len(_filas(client)) == 1

    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.parametrize(
        "content_type",
        [
            'application/json; a="sin cerrar',
            'application/json; a="x"y',
            'application/json; "a"=b',
            'application/json; a="\x7f"',
            "application/json; charset",
            "application/json; =utf-8",
            'application/json; a="b" c',
        ],
    )
    def test_parametros_invalidos_responden_422(
        self, client: TestClient, content_type: str
    ) -> None:
        response = client.post(
            "/personas", content=json.dumps(_PAYLOAD), headers={"Content-Type": content_type}
        )
        _assert_422(response)
        assert _filas(client) == []


class TestPrecedenciaConDuplicado:
    """GATE2-ATTEMPT5-AGY-FUNC-002 / GK-TRACE-002: 422 gana sobre 409 (requirements.md §3)."""

    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.req("FEAT-000:REQ-01.6")
    def test_menor_de_edad_con_documento_duplicado_responde_422(self, client: TestClient) -> None:
        assert client.post("/personas", json=_PAYLOAD).status_code == 201
        original = _filas(client)
        menor = {**_PAYLOAD, "nombre": "Otro", "fecha_nacimiento": "2010-01-01"}
        response = client.post("/personas", json=menor)
        _assert_422(response)
        assert _filas(client) == original

    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.req("FEAT-000:REQ-01.6")
    def test_entrada_invalida_con_documento_duplicado_responde_422(
        self, client: TestClient
    ) -> None:
        assert client.post("/personas", json=_PAYLOAD).status_code == 201
        original = _filas(client)
        invalida = {**_PAYLOAD, "email": "sin-arroba"}
        response = client.post("/personas", json=invalida)
        _assert_422(response)
        assert _filas(client) == original


class TestJSONNoInteroperable:
    """GATE2-ATTEMPT5-AGY-SEC-003 y AGY-SEC-002: el cuerpo inválido es 422, nunca 500."""

    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.req("FEAT-000:REQ-01.6")
    @pytest.mark.parametrize(
        "cuerpo",
        [
            '{"nombre":"Nombre","apellido":"Apellido","tipo_documento":"DNI",'
            '"numero_documento":"30123456","fecha_nacimiento":"1990-05-17",'
            '"email":"\\ud800@example.test"}',
            '{"nombre":"Nombre","apellido":"Apellido","tipo_documento":"DNI",'
            '"numero_documento":"30123456","fecha_nacimiento":"1990-05-17",'
            '"email":"a@\\udfff"}',
            '{"\\ud83d":"x","nombre":"Nombre","apellido":"Apellido","tipo_documento":"DNI",'
            '"numero_documento":"30123456","fecha_nacimiento":"1990-05-17"}',
        ],
    )
    def test_surrogate_suelto_responde_422(self, client: TestClient, cuerpo: str) -> None:
        response = client.post(
            "/personas", content=cuerpo, headers={"Content-Type": "application/json"}
        )
        _assert_422(response)
        assert _filas(client) == []

    @pytest.mark.req("FEAT-000:REQ-01.1")
    def test_par_de_surrogates_valido_se_guarda(self, client: TestClient) -> None:
        cuerpo = json.dumps({**_PAYLOAD, "email": "\U0001f600@example.test"})
        response = client.post(
            "/personas", content=cuerpo, headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 201
        assert _filas(client)[0]["email"] == "\U0001f600@example.test"

    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.req("FEAT-000:REQ-01.6")
    @pytest.mark.parametrize(
        "cuerpo",
        [
            "[" * 4000 + "]" * 4000,
            '{"a":' * 1300 + "1" + "}" * 1300,
            '{"nombre":' + "[" * 3900 + "]" * 3900 + "}",
        ],
    )
    def test_json_profundamente_anidado_responde_422(self, client: TestClient, cuerpo: str) -> None:
        assert len(cuerpo.encode()) <= 8192
        response = client.post(
            "/personas", content=cuerpo, headers={"Content-Type": "application/json"}
        )
        _assert_422(response)
        assert _filas(client) == []


class TestContentTypeSinRetrocesoExponencial:
    """La gramática de Content-Type no admite ReDoS con cadenas de `;` y blancos (256 bytes)."""

    @pytest.mark.req("FEAT-000:REQ-01.5")
    def test_content_type_adversario_responde_rapido(self, client: TestClient) -> None:
        import time

        adversarios = [
            "application/json" + "; " * 119 + "x",
            "application/json" + " \t" * 119 + "x",
            "application/json" + " ; " * 79 + "x",
            'application/json; a="' + "\\\\" * 116 + "x",
        ]
        for content_type in adversarios:
            assert len(content_type) <= 256
            inicio = time.perf_counter()
            response = client.post(
                "/personas", content=json.dumps(_PAYLOAD), headers={"Content-Type": content_type}
            )
            assert time.perf_counter() - inicio < 2
            _assert_422(response)
        assert _filas(client) == []


class TestRecursionDelParser:
    """GATE2-ATTEMPT5-AGY-SEC-002: un RecursionError del parser JSON es Entrada inválida."""

    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.req("FEAT-000:REQ-01.6")
    def test_recursion_error_del_parser_responde_422(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # El límite de recursión efectivo depende del intérprete y del hilo: se fuerza el caso
        # que el auditor observó con `"[" * 1500 + "]" * 1500`.
        from alta_personas.modules.personas.presentation import router

        def loads_profundo(*_: object, **__: object) -> object:
            raise RecursionError("maximum recursion depth exceeded while decoding a JSON array")

        from types import SimpleNamespace

        json_del_router = SimpleNamespace(
            loads=loads_profundo, JSONDecodeError=json.JSONDecodeError
        )
        monkeypatch.setattr(router, "json", json_del_router)
        response = client.post(
            "/personas",
            content="[" * 1500 + "]" * 1500,
            headers={"Content-Type": "application/json"},
        )
        _assert_422(response)
        assert _filas(client) == []


class TestErrorDeArranqueSinValores:
    """GATE2-ATTEMPT5-AGY-FUNC-003, AGY-QUAL-001 y AGY-SEC-004: el arranque no revela la URL."""

    @pytest.mark.req("FEAT-000:REQ-01.8")
    @pytest.mark.parametrize(
        "url",
        [
            "postgresql://usuario:MRKarranque1@host/x",
            "mysql://MRKarranque2@host/x",
            "sqlite://usuario:MRKarranque3@host/x",
            "sqlite:MRKarranque4",
        ],
    )
    def test_url_invalida_falla_con_texto_fijo(
        self, url: str, caplog: pytest.LogCaptureFixture
    ) -> None:
        from alta_personas.shared.settings import ConfiguracionInvalida

        caplog.set_level(logging.DEBUG)
        with pytest.raises(ConfiguracionInvalida) as error:
            crear_app(Settings(database_url=SecretStr(url)), ClockFijo(date(2024, 1, 15)))
        marcador = url[url.index("MRK") :].split("@")[0]
        assert marcador not in str(error.value)
        assert marcador not in repr(error.value)
        assert error.value.__cause__ is None
        assert error.value.__suppress_context__ is True
        assert all(marcador not in f"{r.getMessage()} {r.__dict__}" for r in caplog.records)

    @pytest.mark.req("FEAT-000:REQ-01.8")
    def test_desde_entorno_lee_ap_database_url(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("AP_DATABASE_URL", "sqlite://")
        assert Settings.desde_entorno().database_url.get_secret_value() == "sqlite://"

    @pytest.mark.req("FEAT-000:REQ-01.8")
    def test_desde_entorno_relanza_sin_valor(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from pydantic_settings import BaseSettings

        from alta_personas.shared.settings import ConfiguracionInvalida

        def init_invalido(self: Settings, **_: object) -> None:
            BaseSettings.__init__(self, database_url=["MRKentorno"])

        monkeypatch.setattr(Settings, "__init__", init_invalido)
        with pytest.raises(ConfiguracionInvalida) as error:
            Settings.desde_entorno()
        assert "MRKentorno" not in str(error.value)
        assert error.value.__cause__ is None
        assert error.value.__suppress_context__ is True


class Test405Y413ConAllow:
    """GATE2-ATTEMPT5-AGY-FUNC-004: 405 y 413 declaran Allow: POST y no reflejan la entrada."""

    @pytest.mark.req("FEAT-000:REQ-01.9")
    @pytest.mark.req("FEAT-000:REQ-01.10")
    def test_405_no_refleja_en_cuerpo_encabezados_ni_logs(
        self, client: TestClient, caplog: pytest.LogCaptureFixture
    ) -> None:
        caplog.set_level(logging.DEBUG)
        response = client.get("/personas?nombre=MRKquery405", headers={"X-Dato": "MRKheader405"})
        assert response.status_code == 405
        assert response.headers["allow"] == "POST"
        assert response.json()["code"] == "METODO_NO_PERMITIDO"
        for marcador in ("MRKquery405", "MRKheader405"):
            assert marcador not in response.text
            assert all(marcador not in valor for valor in response.headers.values())
            assert all(
                marcador not in f"{r.getMessage()} {r.__dict__}"
                for r in caplog.records
                if r.name.startswith("alta_personas")
            )

    @pytest.mark.req("FEAT-000:REQ-01.5")
    def test_413_declara_allow_post(self, client: TestClient) -> None:
        response = client.post(
            "/personas", content=b"x" * 8193, headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 413
        assert response.headers["allow"] == "POST"
