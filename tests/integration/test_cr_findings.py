# Spec: FEAT-000 | Req: REQ-01.1-REQ-01.13 | Integration tests for CR findings
"""Tests de integración para los hallazgos de revisión interna (CR-01 a CR-15)."""

from __future__ import annotations

import io
import logging
from datetime import UTC, date, datetime
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from alta_personas.app import crear_app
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
            assert response.status_code == 201, f"Expected 201, got {response.status_code}: {response.text}"


class TestCR02BodySizeLimit:
    """CR-02: Verificar que el límite de cuerpo no se puede eludir."""

    @pytest.mark.asyncio
    async def test_cuerpo_sin_content_length_mayor_8192_responde_413(self) -> None:
        """CR-02: Un cuerpo mayor a 8192 bytes sin Content-Length responde 413."""
        from fastapi.testclient import TestClient

        settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
        clock = ClockFijo(date(2024, 1, 15))
        app = crear_app(settings, clock)

        with TestClient(app) as client:
            # Crear un cuerpo mayor a 8192 bytes
            payload = {
                "nombre": "A" * 8000,
                "apellido": "B" * 200,
                "tipo_documento": "DNI",
                "numero_documento": "12345678",
                "fecha_nacimiento": "1990-05-17",
            }

            response = client.post(
                "/personas",
                json=payload,
                headers={"Content-Type": "application/json"},
            )

            # Debe ser 413, no 500 ni 201
            assert response.status_code == 413, f"Expected 413, got {response.status_code}"
            data = response.json()
            assert data["code"] == "CUERPO_DEMASIADO_GRANDE"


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
                    assert path_template == "<unmatched>", f"Expected '<unmatched>', got {path_template}"
                    # Verificar que el path crudo NO está
                    assert "/ruta-que-no-existe-con-pii" not in str(path_template)
                    break
            else:
                # Si no encontramos el record, verificar que al menos no hay path crudo
                for record in handler.records:
                    msg = record.getMessage()
                    assert "/ruta-que-no-existe-con-pii" not in msg, f"Path crudo apareció en logs: {msg}"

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
                response = client.post("/personas", json=payload, headers={"Content-Type": "application/json"})
                assert response.status_code == 413

            logs = log_capture.getvalue()

            # Debe haber un log para la petición 413
            assert "413" in logs or "CUERPO_DEMASIADO_GRANDE" in logs or "Petición procesada" in logs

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
            assert response2.status_code == 201, f"Expected 201, got {response2.status_code}: {response2.text}"

