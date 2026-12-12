# Spec: FEAT-000 | Req: REQ-01.1-REQ-01.13 | Integration tests
"""Tests de integración de la API de Alta de Persona."""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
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


@pytest.fixture
def app():
    """Crea la aplicación de prueba."""
    settings = Settings(database_url=__import__("pydantic").SecretStr("sqlite://"))
    clock = ClockFijo(date(2024, 1, 15))

    # Crear engine para tests
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.orm import Session

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    metadata.create_all(engine)

    app = crear_app(settings, clock)
    app.state.engine = engine
    app.state.sessionmaker = sessionmaker(bind=engine, class_=Session)

    yield app

    engine.dispose()


@pytest.fixture
async def client(app):
    """Cliente HTTP asíncrono para tests."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


class TestAltaPersonaAPI:
    """Tests de integración de la API de Alta de Persona."""

    @pytest.mark.req("FEAT-000:REQ-01.1")
    @pytest.mark.req("FEAT-000:REQ-01.2")
    @pytest.mark.asyncio
    async def test_alta_persona_responde_201(self, client: AsyncClient) -> None:
        """Una entrada válida responde 201."""
        payload = {
            "nombre": "Juan",
            "apellido": "Pérez",
            "tipo_documento": "DNI",
            "numero_documento": "12345678",
            "fecha_nacimiento": "1990-05-17",
            "email": "juan@test.com",
        }

        response = await client.post(
            "/personas",
            json=payload,
            headers={"Content-Type": "application/json"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["nombre"] == "Juan"
        assert data["apellido"] == "Pérez"
        assert data["tipo_documento"] == "DNI"
        assert data["numero_documento"] == "12345678"
        assert data["fecha_nacimiento"] == "1990-05-17"
        assert data["email"] == "juan@test.com"
        # ID es UUID v4 canónico
        uuid = UUID(data["id"])
        assert uuid.version == 4

    @pytest.mark.req("FEAT-000:REQ-01.3")
    @pytest.mark.asyncio
    async def test_alta_duplicado_responde_409(self, client: AsyncClient) -> None:
        """Un documento duplicado responde 409."""
        payload = {
            "nombre": "Juan",
            "apellido": "Pérez",
            "tipo_documento": "DNI",
            "numero_documento": "11111111",
            "fecha_nacimiento": "1990-05-17",
            "email": "juan@test.com",
        }

        # Primera alta
        await client.post("/personas", json=payload, headers={"Content-Type": "application/json"})

        # Segunda alta con mismo documento
        payload2 = {
            "nombre": "Otro",
            "apellido": "Nombre",
            "tipo_documento": "DNI",
            "numero_documento": "11111111",
            "fecha_nacimiento": "1985-01-01",
            "email": None,
        }
        response = await client.post(
            "/personas", json=payload2, headers={"Content-Type": "application/json"}
        )

        assert response.status_code == 409
        data = response.json()
        assert data["code"] == "DOCUMENTO_DUPLICADO"

    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.asyncio
    async def test_entrada_invalida_responde_422(self, client: AsyncClient) -> None:
        """Una entrada inválida responde 422."""
        payload = {
            "nombre": "Juan",
            "apellido": "Pérez",
            "tipo_documento": "DNI",
            "numero_documento": "invalido",
            "fecha_nacimiento": "1990-05-17",
        }

        response = await client.post(
            "/personas", json=payload, headers={"Content-Type": "application/json"}
        )

        assert response.status_code == 422
        data = response.json()
        assert data["code"] == "ENTRADA_INVALIDA"

    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.asyncio
    async def test_menor_de_edad_responde_422(self, client: AsyncClient) -> None:
        """Una persona menor de edad responde 422."""
        payload = {
            "nombre": "Menor",
            "apellido": "DeEdad",
            "tipo_documento": "DNI",
            "numero_documento": "22222222",
            "fecha_nacimiento": "2015-01-01",
        }

        response = await client.post(
            "/personas", json=payload, headers={"Content-Type": "application/json"}
        )

        assert response.status_code == 422
        data = response.json()
        assert data["code"] == "ENTRADA_INVALIDA"

    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.asyncio
    async def test_content_type_invalido_responde_422(self, client: AsyncClient) -> None:
        """Un Content-Type inválido responde 422."""
        payload = {"nombre": "Juan", "apellido": "Pérez"}

        response = await client.post(
            "/personas",
            content=str(payload),
            headers={"Content-Type": "text/plain"},
        )

        assert response.status_code == 422

    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.asyncio
    async def test_query_param_responde_422(self, client: AsyncClient) -> None:
        """Un query parameter responde 422."""
        payload = {
            "nombre": "Juan",
            "apellido": "Pérez",
            "tipo_documento": "DNI",
            "numero_documento": "33333333",
            "fecha_nacimiento": "1990-05-17",
        }

        response = await client.post(
            "/personas?extra=param",
            json=payload,
            headers={"Content-Type": "application/json"},
        )

        assert response.status_code == 422

    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.asyncio
    async def test_clave_extra_responde_422(self, client: AsyncClient) -> None:
        """Una clave extra responde 422."""
        payload = {
            "nombre": "Juan",
            "apellido": "Pérez",
            "tipo_documento": "DNI",
            "numero_documento": "44444444",
            "fecha_nacimiento": "1990-05-17",
            "clave_extra": "valor",
        }

        response = await client.post(
            "/personas", json=payload, headers={"Content-Type": "application/json"}
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_404_en_personas_slash(self, client: AsyncClient) -> None:
        """La ruta /personas/ responde 404."""
        response = await client.post("/personas/", json={})
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_405_en_get_personas(self, client: AsyncClient) -> None:
        """GET /personas responde 405."""
        response = await client.get("/personas")
        assert response.status_code == 405

    @pytest.mark.asyncio
    async def test_correlation_id_en_respuesta(self, client: AsyncClient) -> None:
        """Cada respuesta tiene un correlation_id."""
        payload = {
            "nombre": "Juan",
            "apellido": "Pérez",
            "tipo_documento": "DNI",
            "numero_documento": "55555555",
            "fecha_nacimiento": "1990-05-17",
        }

        response = await client.post(
            "/personas", json=payload, headers={"Content-Type": "application/json"}
        )

        assert "X-Correlation-ID" in response.headers
        correlation_id = response.headers["X-Correlation-ID"]
        uuid = UUID(correlation_id)
        assert uuid.version == 4

    @pytest.mark.req("FEAT-000:REQ-01.1")
    @pytest.mark.asyncio
    async def test_alta_sin_email(self, client: AsyncClient) -> None:
        """Una persona sin email se da de alta correctamente."""
        payload = {
            "nombre": "Sin",
            "apellido": "Email",
            "tipo_documento": "DNI",
            "numero_documento": "66666666",
            "fecha_nacimiento": "1990-05-17",
        }

        response = await client.post(
            "/personas", json=payload, headers={"Content-Type": "application/json"}
        )

        assert response.status_code == 201
        data = response.json()
        assert data["email"] is None

    @pytest.mark.asyncio
    async def test_pasaporte_valido(self, client: AsyncClient) -> None:
        """Un pasaporte válido se acepta."""
        payload = {
            "nombre": "Juan",
            "apellido": "Pérez",
            "tipo_documento": "PASAPORTE",
            "numero_documento": "ABC123456",
            "fecha_nacimiento": "1990-05-17",
        }

        response = await client.post(
            "/personas", json=payload, headers={"Content-Type": "application/json"}
        )

        assert response.status_code == 201
        data = response.json()
        assert data["tipo_documento"] == "PASAPORTE"
        assert data["numero_documento"] == "ABC123456"
