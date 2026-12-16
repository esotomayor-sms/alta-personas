# Spec: FEAT-000 | Req: REQ-01.1, REQ-01.2, REQ-01.3, REQ-01.4 | Unit tests del caso de uso
"""Tests unitarios del caso de uso AltaPersona."""

from __future__ import annotations

from datetime import UTC, date, datetime
from uuid import UUID
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from alta_personas.modules.personas.application.alta_persona import AltaPersona
from alta_personas.modules.personas.application.dto import DatosAlta, PersonaDTO
from alta_personas.modules.personas.domain.persona import (
    DocumentoDuplicadoError,
    PersonaMenorDeEdadError,
    TipoDocumento,
)
from alta_personas.modules.personas.infrastructure.repositorio_sql import RepositorioPersonasSQL
from alta_personas.modules.personas.infrastructure.tabla_personas import personas
from alta_personas.shared.db import metadata


class ClockFijo:
    """Reloj fijo para tests."""

    def __init__(self, fecha: date) -> None:
        self._fecha = fecha

    def now(self) -> datetime:
        """Retorna el instante fijo en UTC."""
        return datetime.combine(self._fecha, datetime.min.time(), tzinfo=UTC)


class TestAltaPersona:
    """Tests del caso de uso AltaPersona."""

    @pytest.fixture
    def clock_fijo(self) -> ClockFijo:
        """Reloj fijo en 2024-01-15."""
        return ClockFijo(date(2024, 1, 15))

    @pytest.fixture
    def session(self) -> Session:
        """Crea una sesión SQLite en memoria."""
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        metadata.create_all(engine)
        SessionLocal = sessionmaker(bind=engine, class_=Session)
        return SessionLocal()

    @pytest.fixture
    def datos_alta_validos(self) -> DatosAlta:
        """Datos válidos para el alta."""
        return DatosAlta(
            nombre="Juan",
            apellido="Pérez",
            tipo_documento=TipoDocumento.DNI,
            numero_documento="12345678",
            fecha_nacimiento=date(1990, 5, 17),
            email="juan@test.com",
        )

    @pytest.mark.req("FEAT-000:REQ-01.1")
    @pytest.mark.req("FEAT-000:REQ-01.2")
    def test_alta_persona_crea_persona(
        self,
        clock_fijo: ClockFijo,
        session: Session,
        datos_alta_validos: DatosAlta,
    ) -> None:
        """AltaPersona crea una persona y devuelve el DTO."""
        repositorio = RepositorioPersonasSQL(session)
        servicio = AltaPersona(repositorio, clock_fijo)

        resultado = servicio.ejecutar(datos_alta_validos)

        identificador = UUID(str(resultado.id))
        assert identificador.version == 4
        assert str(identificador) == str(resultado.id)
        assert resultado.nombre == "Juan"
        assert resultado.apellido == "Pérez"
        assert resultado.tipo_documento == TipoDocumento.DNI
        assert resultado.numero_documento == "12345678"
        assert resultado.fecha_nacimiento == date(1990, 5, 17)
        assert resultado.email == "juan@test.com"

    @pytest.mark.req("FEAT-000:REQ-01.5")
    def test_alta_persona_menor_de_edad_lanza_error(
        self,
        clock_fijo: ClockFijo,
        session: Session,
    ) -> None:
        """AltaPersona rechaza una persona menor de edad."""
        datos = DatosAlta(
            nombre="Menor",
            apellido="DeEdad",
            tipo_documento=TipoDocumento.DNI,
            numero_documento="12345678",
            fecha_nacimiento=date(2010, 1, 1),  # 14 años en 2024
            email=None,
        )
        repositorio = RepositorioPersonasSQL(session)
        servicio = AltaPersona(repositorio, clock_fijo)
        with pytest.raises(PersonaMenorDeEdadError):
            servicio.ejecutar(datos)

    @pytest.mark.req("FEAT-000:REQ-01.3")
    def test_alta_persona_documento_duplicado_lanza_error(
        self,
        clock_fijo: ClockFijo,
        session: Session,
        datos_alta_validos: DatosAlta,
    ) -> None:
        """AltaPersona rechaza un documento duplicado."""
        repositorio = RepositorioPersonasSQL(session)
        servicio = AltaPersona(repositorio, clock_fijo)

        # Primera alta
        servicio.ejecutar(datos_alta_validos)

        # Segunda alta con mismo documento
        datos_duplicados = DatosAlta(
            nombre="Otro",
            apellido="Nombre",
            tipo_documento=TipoDocumento.DNI,
            numero_documento="12345678",  # Mismo número
            fecha_nacimiento=date(1985, 1, 1),
            email=None,
        )
        with pytest.raises(DocumentoDuplicadoError):
            servicio.ejecutar(datos_duplicados)

    @pytest.mark.req("FEAT-000:REQ-01.1")
    @pytest.mark.req("FEAT-000:REQ-01.12")
    def test_alta_persona_confirma_una_sola_vez(
        self,
        clock_fijo: ClockFijo,
        session: Session,
        datos_alta_validos: DatosAlta,
    ) -> None:
        """AltaPersona llama a confirmar exactamente una vez mediante el spy."""
        repositorio = RepositorioPersonasSQL(session)
        repositorio_spy = MagicMock(wraps=repositorio)
        servicio = AltaPersona(repositorio_spy, clock_fijo)

        servicio.ejecutar(datos_alta_validos)

        assert repositorio_spy.confirmar.call_count == 1

    @pytest.mark.req("FEAT-000:REQ-01.12")
    def test_alta_persona_error_revierte(
        self,
        clock_fijo: ClockFijo,
        session: Session,
        datos_alta_validos: DatosAlta,
    ) -> None:
        """AltaPersona llama a revertir si hay error en confirmar."""
        repositorio = RepositorioPersonasSQL(session)
        servicio = AltaPersona(repositorio, clock_fijo)

        # confirmar falla después de agregar: el caso de uso debe revertir una vez
        with (
            patch.object(repositorio, "confirmar", side_effect=RuntimeError("Error")),
            patch.object(repositorio, "revertir", wraps=repositorio.revertir) as revertir_spy,
        ):
            with pytest.raises(RuntimeError):
                servicio.ejecutar(datos_alta_validos)

        assert revertir_spy.call_count == 1
        # La fila agregada quedó revertida: la sesión ya no la ve
        assert session.scalar(select(func.count()).select_from(personas)) == 0

    @pytest.mark.req("FEAT-000:REQ-01.4")
    @pytest.mark.req("FEAT-000:REQ-01.12")
    def test_alta_persona_error_no_persiste(
        self,
        clock_fijo: ClockFijo,
        session: Session,
        datos_alta_validos: DatosAlta,
    ) -> None:
        """Una segunda Alta que falla en confirmar se revierte y no queda persistida."""
        repositorio = RepositorioPersonasSQL(session)
        AltaPersona(repositorio, clock_fijo).ejecutar(datos_alta_validos)

        datos_segunda_alta = DatosAlta(
            nombre="Otro",
            apellido="Nombre",
            tipo_documento=TipoDocumento.DNI,
            numero_documento="87654321",
            fecha_nacimiento=date(1995, 1, 1),
            email=None,
        )
        repositorio_spy = MagicMock(wraps=repositorio)
        repositorio_spy.confirmar.side_effect = RuntimeError("fallo de confirmar")
        servicio = AltaPersona(repositorio_spy, clock_fijo)

        with pytest.raises(RuntimeError):
            servicio.ejecutar(datos_segunda_alta)

        assert repositorio_spy.confirmar.call_count == 1
        assert repositorio_spy.revertir.call_count == 1
        assert session.scalar(select(func.count()).select_from(personas)) == 1

    @pytest.mark.req("FEAT-000:REQ-01.1")
    def test_alta_persona_sin_email(
        self,
        clock_fijo: ClockFijo,
        session: Session,
    ) -> None:
        """AltaPersona acepta persona sin email."""
        datos = DatosAlta(
            nombre="Sin",
            apellido="Email",
            tipo_documento=TipoDocumento.DNI,
            numero_documento="12345678",
            fecha_nacimiento=date(1990, 1, 1),
            email=None,
        )
        repositorio = RepositorioPersonasSQL(session)
        servicio = AltaPersona(repositorio, clock_fijo)

        resultado = servicio.ejecutar(datos)

        assert resultado.email is None
