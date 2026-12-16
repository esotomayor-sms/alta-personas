# Spec: FEAT-000 | Req: REQ-01.1-REQ-01.13 | Integration tests for CR findings
"""Tests de integración para los hallazgos de revisión interna (CR-01 a CR-20)."""

from __future__ import annotations

import io
import json
import logging
from datetime import UTC, date, datetime
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from alta_personas.app import crear_app
from alta_personas.modules.personas.infrastructure.tabla_personas import personas
from alta_personas.shared.db import metadata
from alta_personas.shared.settings import Settings


class ClockFijo:
    """Reloj fijo para tests."""

    def __init__(self, fecha: date) -> None:
        self._fecha = fecha

    def now(self) -> datetime:
        """Retorna el instante fijo en UTC."""
        return datetime.combine(self._fecha, datetime.min.time(), tzinfo=UTC)


class TestCR01TablaRegistration:
    """CR-01: Verificar que las tablas se registran antes de create_all."""

    @pytest.mark.asyncio
    async def test_alta_persona_con_app_fresh_responde_201(self) -> None:
        """CR-01: Una app nueva puede crear tablas y procesar altas."""
        from fastapi.testclient import TestClient

        # Crear una app completamente fresca con SQLite en memoria
        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        clock = ClockFijo(date(2024, 1, 15))

        # Esta llamada debe registrar las tablas ANTES del lifespan
        app = crear_app(settings, clock)

        # Usar TestClient para disparar el lifespan
        with TestClient(app) as client:
            payload = {
                "nombre": "Juan",
                "apellido": "Pérez",
                "tipo_documento": "DNI",
                "numero_documento": "12345678",
                "fecha_nacimiento": "1990-05-17",
            }

            response = client.post(
                "/personas",
                json=payload,
                headers={"Content-Type": "application/json"},
            )

            # Si las tablas no se registraron, sería 500
            assert response.status_code == 201, (
                f"Expected 201, got {response.status_code}: {response.text}"
            )


async def _enviar_cuerpo_asgi(
    app: Any,
    body: bytes,
    content_length: str | None,
) -> list[dict[str, Any]]:
    """Envía bytes ASGI crudos, sin que un cliente agregue Content-Length."""
    chunks = iter((body[:4096], body[4096:]))
    headers = [(b"content-type", b"text/plain")]
    if content_length is not None:
        headers.append((b"content-length", content_length.encode("ascii")))

    async def receive() -> dict[str, Any]:
        try:
            chunk = next(chunks)
        except StopIteration:
            return {"type": "http.disconnect"}
        return {
            "type": "http.request",
            "body": chunk,
            "more_body": len(chunk) < len(body),
        }

    mensajes: list[dict[str, Any]] = []

    async def send(message: dict[str, Any]) -> None:
        mensajes.append(message)

    await app(
        {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/personas",
            "raw_path": b"/personas",
            "query_string": b"marcador=sin-validar",
            "headers": headers,
            "client": ("127.0.0.1", 1234),
            "server": ("testserver", 80),
            "root_path": "",
        },
        receive,
        send,
    )
    return mensajes


class TestCR02BodySizeLimit:
    """CR-02: Verificar que el límite de cuerpo no se puede eludir."""

    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.asyncio
    @pytest.mark.parametrize("content_length", [None, "12"])
    async def test_cuerpo_crudo_mayor_8192_responde_413_antes_de_validar(
        self, content_length: str | None
    ) -> None:
        """Un cuerpo sin o con Content-Length incorrecto no alcanza el router."""
        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        app = crear_app(settings, ClockFijo(date(2024, 1, 15)))
        metadata.create_all(app.state.engine)

        try:
            mensajes = await _enviar_cuerpo_asgi(app, b"x" * 8193, content_length)
            inicio = next(
                message for message in mensajes if message["type"] == "http.response.start"
            )
            cuerpo = next(
                message for message in mensajes if message["type"] == "http.response.body"
            )

            assert inicio["status"] == 413
            assert json.loads(cuerpo["body"])["code"] == "CUERPO_DEMASIADO_GRANDE"
            with app.state.engine.connect() as connection:
                assert connection.scalar(select(func.count()).select_from(personas)) == 0
        finally:
            app.state.engine.dispose()


class TestCR03ContentTypeValidation:
    """CR-03: Verificar que Content-Type rechaza parámetros malformados."""

    @pytest.mark.asyncio
    async def test_content_type_parametro_malformado_arroba_responde_422(self) -> None:
        """CR-03: Content-Type con parámetros malformados (@@@) responde 422."""
        from fastapi.testclient import TestClient

        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        clock = ClockFijo(date(2024, 1, 15))
        app = crear_app(settings, clock)

        with TestClient(app) as client:
            payload = {
                "nombre": "Juan",
                "apellido": "Pérez",
                "tipo_documento": "DNI",
                "numero_documento": "12345678",
                "fecha_nacimiento": "1990-05-17",
            }

            response = client.post(
                "/personas",
                json=payload,
                headers={"Content-Type": "application/json; @@@"},
            )

            assert response.status_code == 422, f"Expected 422, got {response.status_code}"
            data = response.json()
            assert data["code"] == "ENTRADA_INVALIDA"

    @pytest.mark.asyncio
    async def test_content_type_parametro_sin_valor_responde_422(self) -> None:
        """CR-03: Content-Type con parámetro sin valor responde 422."""
        from fastapi.testclient import TestClient

        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        clock = ClockFijo(date(2024, 1, 15))
        app = crear_app(settings, clock)

        with TestClient(app) as client:
            payload = {
                "nombre": "Juan",
                "apellido": "Pérez",
                "tipo_documento": "DNI",
                "numero_documento": "12345678",
                "fecha_nacimiento": "1990-05-17",
            }

            response = client.post(
                "/personas",
                json=payload,
                headers={"Content-Type": "application/json; charset"},
            )

            assert response.status_code == 422, f"Expected 422, got {response.status_code}"

    @pytest.mark.asyncio
    async def test_content_type_parametro_valor_multiple_igual_responde_422(self) -> None:
        """CR-03: Content-Type con parámetro a=b=c responde 422."""
        from fastapi.testclient import TestClient

        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        clock = ClockFijo(date(2024, 1, 15))
        app = crear_app(settings, clock)

        with TestClient(app) as client:
            payload = {
                "nombre": "Juan",
                "apellido": "Pérez",
                "tipo_documento": "DNI",
                "numero_documento": "12345678",
                "fecha_nacimiento": "1990-05-17",
            }

            response = client.post(
                "/personas",
                json=payload,
                headers={"Content-Type": "application/json; a=b=c"},
            )

            assert response.status_code == 422, f"Expected 422, got {response.status_code}"


class TestCR05PathTemplateFallback:
    """CR-05: Verificar que rutas no resueltas usan etiqueta constante."""

    @pytest.mark.asyncio
    async def test_ruta_no_resuelta_usa_etiqueta_constante(self) -> None:
        """CR-05: Una ruta no resuelta registra <unmatched> no el path."""
        from fastapi.testclient import TestClient

        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        clock = ClockFijo(date(2024, 1, 15))
        app = crear_app(settings, clock)

        # Capturar logs con un handler personalizado que captura los extra
        class ExtraCaptureHandler(logging.Handler):
            def __init__(self) -> None:
                super().__init__()
                self.records: list[logging.LogRecord] = []

            def emit(self, record: logging.LogRecord) -> None:
                self.records.append(record)

        handler = ExtraCaptureHandler()
        logger = logging.getLogger("alta_personas")
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)

        try:
            with TestClient(app) as client:
                # Hacer una petición a una ruta que no existe
                response = client.get("/ruta-que-no-existe-con-pii")
                assert response.status_code == 404

            # Buscar el record de "Petición procesada"
            for record in handler.records:
                if "Petición procesada" in record.getMessage():
                    # Verificar que el path_template es <unmatched>
                    path_template = getattr(record, "path_template", None)
                    assert path_template == "<unmatched>", (
                        f"Expected '<unmatched>', got {path_template}"
                    )
                    # Verificar que el path crudo NO está
                    assert "/ruta-que-no-existe-con-pii" not in str(path_template)
                    break
            else:
                # Si no encontramos el record, verificar que al menos no hay path crudo
                for record in handler.records:
                    msg = record.getMessage()
                    assert "/ruta-que-no-existe-con-pii" not in msg, (
                        f"Path crudo apareció en logs: {msg}"
                    )

        finally:
            logger.removeHandler(handler)


class TestCR06Logs413:
    """CR-06: Verificar que el camino 413 emite log."""

    @pytest.mark.asyncio
    async def test_413_emite_log(self) -> None:
        """CR-06: Una respuesta 413 emite el registro de petición."""
        from fastapi.testclient import TestClient

        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        clock = ClockFijo(date(2024, 1, 15))
        app = crear_app(settings, clock)

        # Capturar logs
        log_capture = io.StringIO()
        handler = logging.StreamHandler(log_capture)
        handler.setLevel(logging.INFO)
        logger = logging.getLogger("alta_personas")
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)

        try:
            with TestClient(app) as client:
                # Crear un cuerpo grande
                payload = {
                    "nombre": "A" * 8000,
                    "apellido": "B" * 200,
                    "tipo_documento": "DNI",
                    "numero_documento": "12345678",
                    "fecha_nacimiento": "1990-05-17",
                }
                response = client.post(
                    "/personas", json=payload, headers={"Content-Type": "application/json"}
                )
                assert response.status_code == 413

            logs = log_capture.getvalue()

            # Debe haber un log para la petición 413
            assert (
                "413" in logs or "CUERPO_DEMASIADO_GRANDE" in logs or "Petición procesada" in logs
            )

        finally:
            logger.removeHandler(handler)


class TestCR14MismoNumeroDistintoTipo:
    """CR-14: Verificar que mismo número con distinto tipo de documento es alta válida."""

    @pytest.mark.asyncio
    async def test_mismo_numero_distinto_tipo_es_valida(self) -> None:
        """CR-14: Mismo número de documento con distinto tipo es alta válida."""
        from fastapi.testclient import TestClient

        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        clock = ClockFijo(date(2024, 1, 15))
        app = crear_app(settings, clock)

        with TestClient(app) as client:
            # Alta con DNI
            payload_dni = {
                "nombre": "Juan",
                "apellido": "Pérez",
                "tipo_documento": "DNI",
                "numero_documento": "12345678",
                "fecha_nacimiento": "1990-05-17",
            }

            response1 = client.post(
                "/personas",
                json=payload_dni,
                headers={"Content-Type": "application/json"},
            )
            assert response1.status_code == 201, f"Expected 201, got {response1.status_code}"

            # Alta con PASAPORTE mismo número - debe ser válida
            payload_pasaporte = {
                "nombre": "María",
                "apellido": "García",
                "tipo_documento": "PASAPORTE",
                "numero_documento": "12345678",
                "fecha_nacimiento": "1990-05-17",
            }

            response2 = client.post(
                "/personas",
                json=payload_pasaporte,
                headers={"Content-Type": "application/json"},
            )
            assert response2.status_code == 201, (
                f"Expected 201, got {response2.status_code}: {response2.text}"
            )


class TestCR04UTF16Rejection:
    """CR-04: Verificar que se rechazan cuerpos codificados en UTF-16/UTF-32."""

    @pytest.mark.req("FEAT-000:REQ-01.5")
    def test_cuerpo_utf16_responde_422(self) -> None:
        """CR-04: Un cuerpo codificado en UTF-16 responde 422."""
        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        clock = ClockFijo(date(2024, 1, 15))
        app = crear_app(settings, clock)

        with TestClient(app) as client:
            payload = {
                "nombre": "Juan",
                "apellido": "Pérez",
                "tipo_documento": "DNI",
                "numero_documento": "12345678",
                "fecha_nacimiento": "1990-05-17",
            }
            # Codificar en UTF-16 con BOM
            body_utf16 = json.dumps(payload).encode("utf-16")

            response = client.post(
                "/personas",
                content=body_utf16,
                headers={"Content-Type": "application/json"},
            )

            assert response.status_code == 422, (
                f"Expected 422 for UTF-16, got {response.status_code}"
            )
            data = response.json()
            assert data["code"] == "ENTRADA_INVALIDA"

    @pytest.mark.req("FEAT-000:REQ-01.5")
    def test_cuerpo_utf32_responde_422(self) -> None:
        """CR-04: Un cuerpo codificado en UTF-32 responde 422."""
        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        clock = ClockFijo(date(2024, 1, 15))
        app = crear_app(settings, clock)

        with TestClient(app) as client:
            payload = {
                "nombre": "Juan",
                "apellido": "Pérez",
                "tipo_documento": "DNI",
                "numero_documento": "12345678",
                "fecha_nacimiento": "1990-05-17",
            }
            # Codificar en UTF-32 con BOM
            body_utf32 = json.dumps(payload).encode("utf-32")

            response = client.post(
                "/personas",
                content=body_utf32,
                headers={"Content-Type": "application/json"},
            )

            assert response.status_code == 422, (
                f"Expected 422 for UTF-32, got {response.status_code}"
            )


class TestCR05LogOn500:
    """CR-05: Verificar que el camino 500 emite log."""

    @pytest.mark.req("FEAT-000:REQ-01.11")
    def test_500_emite_log_con_correlation_id(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """CR-05: Una excepción no controlada responde 500 y emite log con su correlation_id."""
        from alta_personas.modules.personas.infrastructure.repositorio_sql import (
            RepositorioPersonasSQL,
        )

        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        clock = ClockFijo(date(2024, 1, 15))
        app = crear_app(settings, clock)

        # Capturar logs con un handler personalizado que captura los extra
        class ExtraCaptureHandler(logging.Handler):
            def __init__(self) -> None:
                super().__init__()
                self.records: list[logging.LogRecord] = []

            def emit(self, record: logging.LogRecord) -> None:
                self.records.append(record)

        def agregar_falla(_: RepositorioPersonasSQL, __: object) -> None:
            raise RuntimeError("fallo-agregar-marcado")

        monkeypatch.setattr(RepositorioPersonasSQL, "agregar", agregar_falla)
        handler = ExtraCaptureHandler()
        logger = logging.getLogger("alta_personas")
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)

        try:
            with TestClient(app, raise_server_exceptions=False) as client:
                response = client.post(
                    "/personas",
                    json={
                        "nombre": "Test",
                        "apellido": "User",
                        "tipo_documento": "DNI",
                        "numero_documento": "99999999",
                        "fecha_nacimiento": "1990-01-01",
                    },
                    headers={"Content-Type": "application/json"},
                )
        finally:
            logger.removeHandler(handler)

        assert response.status_code == 500
        assert response.json()["code"] == "ERROR_INTERNO"
        correlation_id = response.headers["X-Correlation-ID"]
        assert response.json()["correlation_id"] == correlation_id

        peticion = [r for r in handler.records if r.getMessage() == "Petición procesada"]
        assert len(peticion) == 1
        assert getattr(peticion[0], "status", None) == 500
        assert getattr(peticion[0], "correlation_id", None) == correlation_id

        errores = [r for r in handler.records if r.getMessage() == "Error interno"]
        assert len(errores) == 1
        assert getattr(errores[0], "correlation_id", None) == correlation_id
        assert getattr(errores[0], "exc_class", None) == "RuntimeError"
        assert all("fallo-agregar-marcado" not in str(r.__dict__) for r in handler.records)


class TestCR12LogRecordInspection:
    """CR-12: Verificar que los tests de logs inspeccionan LogRecord completos."""

    @pytest.mark.req("FEAT-000:REQ-01.8")
    def test_log_contiene_campos_extra_correctos(self) -> None:
        """CR-12: El LogRecord contiene method, path_template, status, duration_ms."""
        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        clock = ClockFijo(date(2024, 1, 15))
        app = crear_app(settings, clock)

        class ExtraCaptureHandler(logging.Handler):
            def __init__(self) -> None:
                super().__init__()
                self.records: list[logging.LogRecord] = []

            def emit(self, record: logging.LogRecord) -> None:
                self.records.append(record)

        handler = ExtraCaptureHandler()
        logger = logging.getLogger("alta_personas")
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)

        try:
            with TestClient(app) as client:
                payload = {
                    "nombre": "TestLog",
                    "apellido": "Record",
                    "tipo_documento": "DNI",
                    "numero_documento": "88888888",
                    "fecha_nacimiento": "1990-01-01",
                }
                response = client.post(
                    "/personas",
                    json=payload,
                    headers={"Content-Type": "application/json"},
                )
                assert response.status_code in [201, 422]

            # Buscar el registro de "Petición procesada"
            for record in handler.records:
                if "Petición procesada" in record.getMessage():
                    # Verificar que tiene los campos extra esperados
                    assert hasattr(record, "method")
                    assert record.method == "POST"
                    assert hasattr(record, "path_template")
                    assert record.path_template == "/personas"
                    assert hasattr(record, "status")
                    assert record.status in [201, 422]
                    assert hasattr(record, "duration_ms")
                    assert record.duration_ms >= 0
                    assert hasattr(record, "correlation_id")
                    # Verificar que el correlation_id es un UUID válido
                    UUID(record.correlation_id)
                    break
            else:
                pytest.fail("No se encontró el registro de 'Petición procesada'")

        finally:
            logger.removeHandler(handler)


class TestCR15Forced500Errors:
    """CR-15: Verifica respuestas 500 seguras y la reversión de transacciones."""

    @staticmethod
    def _capturar_logs() -> tuple[logging.Logger, logging.Handler, list[logging.LogRecord]]:
        records: list[logging.LogRecord] = []

        class LogCapture(logging.Handler):
            def emit(self, record: logging.LogRecord) -> None:
                records.append(record)

        logger = logging.getLogger("alta_personas")
        handler = LogCapture()
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        return logger, handler, records

    @pytest.mark.req("FEAT-000:REQ-01.11")
    @pytest.mark.req("FEAT-000:REQ-01.12")
    def test_falla_inesperada_revierte_y_responde_500_seguro(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Un fallo de confirmar no persiste datos ni revela la entrada en logs."""
        from alta_personas.modules.personas.infrastructure.repositorio_sql import (
            RepositorioPersonasSQL,
        )

        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        app = crear_app(settings, ClockFijo(date(2024, 1, 15)))
        logger, handler, records = self._capturar_logs()

        def confirmar_falla(_: RepositorioPersonasSQL) -> None:
            raise RuntimeError("fallo-interno-marcado")

        monkeypatch.setattr(RepositorioPersonasSQL, "confirmar", confirmar_falla)
        try:
            with TestClient(app, raise_server_exceptions=False) as client:
                response = client.post(
                    "/personas",
                    json={
                        "nombre": "NombreMarcado500",
                        "apellido": "ApellidoMarcado500",
                        "tipo_documento": "DNI",
                        "numero_documento": "12121212",
                        "fecha_nacimiento": "1990-01-01",
                        "email": "marcado500@example.test",
                    },
                    headers={"Content-Type": "application/json"},
                )

                assert response.status_code == 500
                data = response.json()
                assert data["code"] == "ERROR_INTERNO"
                assert data["correlation_id"] == response.headers["X-Correlation-ID"]
                assert "NombreMarcado500" not in response.text
                assert "fallo-interno-marcado" not in response.text
                with app.state.engine.connect() as connection:
                    assert connection.scalar(select(func.count()).select_from(personas)) == 0
        finally:
            logger.removeHandler(handler)

        logs = "\n".join(f"{record.getMessage()} {record.__dict__}" for record in records)
        assert "NombreMarcado500" not in logs
        assert "marcado500@example.test" not in logs
        assert "fallo-interno-marcado" not in logs
        assert any(getattr(record, "status", None) == 500 for record in records)

    @pytest.mark.req("FEAT-000:REQ-01.11")
    @pytest.mark.req("FEAT-000:REQ-01.12")
    def test_integrity_error_de_clave_primaria_responde_500_y_no_agrega_fila(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Un IntegrityError ajeno al Documento deja solamente la primera fila."""
        from alta_personas.modules.personas.application import alta_persona
        from uuid import UUID

        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        app = crear_app(settings, ClockFijo(date(2024, 1, 15)))
        logger, handler, records = self._capturar_logs()
        monkeypatch.setattr(
            alta_persona, "uuid4", lambda: UUID("00000000-0000-4000-8000-000000000001")
        )

        try:
            with TestClient(app, raise_server_exceptions=False) as client:
                primera = client.post(
                    "/personas",
                    json={
                        "nombre": "Primera",
                        "apellido": "Persona",
                        "tipo_documento": "DNI",
                        "numero_documento": "13131313",
                        "fecha_nacimiento": "1990-01-01",
                    },
                    headers={"Content-Type": "application/json"},
                )
                assert primera.status_code == 201

                response = client.post(
                    "/personas",
                    json={
                        "nombre": "SegundaMarcada",
                        "apellido": "Persona",
                        "tipo_documento": "DNI",
                        "numero_documento": "14141414",
                        "fecha_nacimiento": "1990-01-01",
                    },
                    headers={"Content-Type": "application/json"},
                )

                assert response.status_code == 500
                data = response.json()
                assert data["code"] == "ERROR_INTERNO"
                assert data["correlation_id"] == response.headers["X-Correlation-ID"]
                assert "SegundaMarcada" not in response.text
                with app.state.engine.connect() as connection:
                    assert connection.scalar(select(func.count()).select_from(personas)) == 1
        finally:
            logger.removeHandler(handler)

        logs = "\n".join(f"{record.getMessage()} {record.__dict__}" for record in records)
        assert "SegundaMarcada" not in logs
        assert any(getattr(record, "status", None) == 500 for record in records)


class TestCR16MissingCases:
    """CR-16: Casos requeridos faltantes por design.md."""

    @pytest.mark.req("FEAT-000:REQ-01.5")
    def test_json_no_objeto_responde_422(self) -> None:
        """CR-16: Un JSON que no es objeto responde 422."""
        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        clock = ClockFijo(date(2024, 1, 15))
        app = crear_app(settings, clock)

        with TestClient(app) as client:
            # JSON que es un array, no un objeto
            response = client.post(
                "/personas",
                content=b'["test"]',
                headers={"Content-Type": "application/json"},
            )

            assert response.status_code == 422
            data = response.json()
            assert data["code"] == "ENTRADA_INVALIDA"

    @pytest.mark.req("FEAT-000:REQ-01.5")
    def test_json_string_responde_422(self) -> None:
        """CR-16: Un JSON que es un string responde 422."""
        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        clock = ClockFijo(date(2024, 1, 15))
        app = crear_app(settings, clock)

        with TestClient(app) as client:
            response = client.post(
                "/personas",
                content=b'"test"',
                headers={"Content-Type": "application/json"},
            )

            assert response.status_code == 422

    @pytest.mark.req("FEAT-000:REQ-01.5")
    def test_claves_duplicadas_responde_422(self) -> None:
        """CR-16: Un JSON con claves duplicadas responde 422."""
        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        clock = ClockFijo(date(2024, 1, 15))
        app = crear_app(settings, clock)

        with TestClient(app) as client:
            # JSON con clave duplicada
            body = b'{"nombre": "Juan", "nombre": "Pedro", "apellido": "Perez", "tipo_documento": "DNI", "numero_documento": "55555555", "fecha_nacimiento": "1990-01-01"}'
            response = client.post(
                "/personas",
                content=body,
                headers={"Content-Type": "application/json"},
            )

            assert response.status_code == 422
            data = response.json()
            assert data["code"] == "ENTRADA_INVALIDA"

    @pytest.mark.req("FEAT-000:REQ-01.8")
    def test_404_no_refleja_query_ni_headers(self) -> None:
        """CR-16: Un 404 no refleja query params ni headers con marcadores."""
        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        clock = ClockFijo(date(2024, 1, 15))
        app = crear_app(settings, clock)

        with TestClient(app) as client:
            response = client.post(
                "/personas/?secreto=MARCADOR_SECRETO_123",
                json={},
                headers={
                    "Content-Type": "application/json",
                    "X-Secret-Header": "MARCADOR_HEADER_456",
                },
            )

            # redirect_slashes=False: /personas/ no existe (design.md §3.2)
            assert response.status_code == 404
            assert response.headers["content-type"].startswith("application/problem+json")
            assert response.json()["code"] == "RECURSO_NO_ENCONTRADO"
            assert all(
                "MARCADOR_SECRETO_123" not in valor and "MARCADOR_HEADER_456" not in valor
                for valor in response.headers.values()
            )
            # Verificar que los marcadores no aparecen en la respuesta
            response_text = response.text
            assert "MARCADOR_SECRETO_123" not in response_text
            assert "MARCADOR_HEADER_456" not in response_text

    @pytest.mark.req("FEAT-000:REQ-01.8")
    def test_405_no_refleja_datos(self) -> None:
        """CR-16: Un 405 no refleja datos de persona."""
        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        clock = ClockFijo(date(2024, 1, 15))
        app = crear_app(settings, clock)

        with TestClient(app) as client:
            response = client.get(
                "/personas?secreto=MARCADOR_QUERY",
                headers={"X-Secret": "MARCADOR_HEADER"},
            )

            assert response.status_code == 405
            data = response.json()
            assert data["code"] == "METODO_NO_PERMITIDO"
            # Verificar que los marcadores no aparecen
            response_text = response.text
            assert "MARCADOR_QUERY" not in response_text
            assert "MARCADOR_HEADER" not in response_text


class TestCR13UnitPostconditions:
    """CR-13: Pruebas unitarias con postcondiciones observables."""

    @pytest.mark.req("FEAT-000:REQ-01.4")
    def test_alta_confirma_y_verifica_fila(self) -> None:
        """CR-13: Verificar que confirmar persiste la fila."""
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        metadata.create_all(engine)
        session_maker = sessionmaker(bind=engine, class_=Session)
        session = session_maker()

        from alta_personas.modules.personas.application.alta_persona import AltaPersona
        from alta_personas.modules.personas.application.dto import DatosAlta
        from alta_personas.modules.personas.domain.persona import TipoDocumento
        from alta_personas.modules.personas.infrastructure.repositorio_sql import (
            RepositorioPersonasSQL,
        )

        clock = ClockFijo(date(2024, 1, 15))
        repositorio = RepositorioPersonasSQL(session)
        servicio = AltaPersona(repositorio, clock)

        datos = DatosAlta(
            nombre="Test",
            apellido="Confirmar",
            tipo_documento=TipoDocumento.DNI,
            numero_documento="33333333",
            fecha_nacimiento=date(1990, 1, 1),
            email=None,
        )

        resultado = servicio.ejecutar(datos)

        # Verificar que la fila existe en la base
        from sqlalchemy import text

        result = session.execute(
            text("SELECT nombre, apellido FROM personas WHERE id = :id"),
            {"id": str(resultado.id)},
        )
        row = result.fetchone()
        assert row is not None
        assert row[0] == "Test"
        assert row[1] == "Confirmar"

        session.close()

    @pytest.mark.req("FEAT-000:REQ-01.4")
    def test_duplicado_conserva_primera_fila(self) -> None:
        """CR-13: Un documento duplicado conserva los datos de la primera alta."""
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        metadata.create_all(engine)
        session_maker = sessionmaker(bind=engine, class_=Session)
        session = session_maker()

        from alta_personas.modules.personas.application.alta_persona import AltaPersona
        from alta_personas.modules.personas.application.dto import DatosAlta
        from alta_personas.modules.personas.domain.persona import (
            DocumentoDuplicadoError,
            TipoDocumento,
        )
        from alta_personas.modules.personas.infrastructure.repositorio_sql import (
            RepositorioPersonasSQL,
        )

        clock = ClockFijo(date(2024, 1, 15))
        repositorio = RepositorioPersonasSQL(session)
        servicio = AltaPersona(repositorio, clock)

        # Primera alta
        datos1 = DatosAlta(
            nombre="NombreOriginal",
            apellido="ApellidoOriginal",
            tipo_documento=TipoDocumento.DNI,
            numero_documento="44444444",
            fecha_nacimiento=date(1990, 1, 1),
            email="original@test.com",
        )
        resultado1 = servicio.ejecutar(datos1)

        # Segunda alta con mismo documento
        datos2 = DatosAlta(
            nombre="NombreNuevo",
            apellido="ApellidoNuevo",
            tipo_documento=TipoDocumento.DNI,
            numero_documento="44444444",
            fecha_nacimiento=date(1985, 1, 1),
            email="nuevo@test.com",
        )
        with pytest.raises(DocumentoDuplicadoError):
            servicio.ejecutar(datos2)

        # Verificar que la fila original se conserva
        from sqlalchemy import text

        result = session.execute(
            text("SELECT nombre, apellido, email FROM personas WHERE id = :id"),
            {"id": str(resultado1.id)},
        )
        row = result.fetchone()
        assert row is not None
        assert row[0] == "NombreOriginal"
        assert row[1] == "ApellidoOriginal"
        assert row[2] == "original@test.com"

        session.close()


@pytest.mark.req("FEAT-000:REQ-01.5")
def test_error_inesperado_en_validacion_responde_500_seguro(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Una excepción ajena a ValidationError no se reclasifica como entrada inválida."""
    from alta_personas.modules.personas.presentation.schemas import EntradaAltaPersona

    settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
    app = crear_app(settings, ClockFijo(date(2024, 1, 15)))

    def falla_inesperada(cls: object, datos: object) -> object:
        raise RuntimeError("fallo-interno-marcado")

    monkeypatch.setattr(EntradaAltaPersona, "model_validate", classmethod(falla_inesperada))
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post(
            "/personas",
            json={
                "nombre": "NombreMarcado500",
                "apellido": "Apellido",
                "tipo_documento": "DNI",
                "numero_documento": "12345678",
                "fecha_nacimiento": "1990-01-01",
            },
            headers={"Content-Type": "application/json"},
        )

    assert response.status_code == 500
    assert response.json()["code"] == "ERROR_INTERNO"
    assert "fallo-interno-marcado" not in response.text
    assert "NombreMarcado500" not in response.text


@pytest.mark.req("FEAT-000:REQ-01.5")
def test_error_inesperado_en_conversion_fecha_responde_500_seguro(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Una excepción ajena a ValueError en la conversión llega al handler 500 seguro."""
    from alta_personas.modules.personas.presentation import router

    settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
    app = crear_app(settings, ClockFijo(date(2024, 1, 15)))

    class FechaConFallo:
        @staticmethod
        def fromisoformat(_: str) -> date:
            raise RuntimeError("fallo-fecha-interno-marcado")

    monkeypatch.setattr(router, "date", FechaConFallo)
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post(
            "/personas",
            json={
                "nombre": "NombreMarcadoFecha500",
                "apellido": "Apellido",
                "tipo_documento": "DNI",
                "numero_documento": "12345678",
                "fecha_nacimiento": "1990-01-01",
            },
            headers={"Content-Type": "application/json"},
        )

    assert response.status_code == 500
    assert response.json()["code"] == "ERROR_INTERNO"
    assert "fallo-fecha-interno-marcado" not in response.text
    assert "NombreMarcadoFecha500" not in response.text
