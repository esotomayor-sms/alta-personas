# Spec: FEAT-000 | Req: REQ-01.1, REQ-01.2, REQ-01.3, REQ-01.4 | Unit tests de dominio
"""Tests unitarios del dominio de Persona."""

from __future__ import annotations

from datetime import date
from uuid import UUID, uuid4

import pytest

from alta_personas.modules.personas.domain.persona import (
    Documento,
    DocumentoDuplicadoError,
    Persona,
    PersonaMenorDeEdadError,
    TipoDocumento,
    exigir_mayoria_de_edad,
)


class TestTipoDocumento:
    """Tests del enum TipoDocumento."""

    def test_dni_existe(self) -> None:
        """DNI es un valor válido."""
        assert TipoDocumento.DNI == "DNI"

    def test_pasaporte_existe(self) -> None:
        """PASAPORTE es un valor válido."""
        assert TipoDocumento.PASAPORTE == "PASAPORTE"


class TestDocumento:
    """Tests del value object Documento."""

    def test_documento_dni(self) -> None:
        """Un documento DNI tiene tipo y número."""
        doc = Documento(tipo=TipoDocumento.DNI, numero="12345678")
        assert doc.tipo == TipoDocumento.DNI
        assert doc.numero == "12345678"

    def test_documento_pasaporte(self) -> None:
        """Un documento PASAPORTE tiene tipo y número."""
        doc = Documento(tipo=TipoDocumento.PASAPORTE, numero="ABC123456")
        assert doc.tipo == TipoDocumento.PASAPORTE
        assert doc.numero == "ABC123456"

    def test_documento_es_frozen(self) -> None:
        """Documento es inmutable (frozen dataclass)."""
        doc = Documento(tipo=TipoDocumento.DNI, numero="12345678")
        with pytest.raises(AttributeError):
            doc.numero = "87654321"  # type: ignore[misc]


class TestPersona:
    """Tests de la entidad Persona."""

    def test_persona_crea_con_datos(self) -> None:
        """Una Persona tiene todos sus campos."""
        persona = Persona(
            id=uuid4(),
            nombre="Juan",
            apellido="Pérez",
            documento=Documento(tipo=TipoDocumento.DNI, numero="12345678"),
            fecha_nacimiento=date(1990, 5, 17),
            email="juan@test.com",
        )
        assert persona.nombre == "Juan"
        assert persona.apellido == "Pérez"
        assert persona.documento.numero == "12345678"
        assert persona.fecha_nacimiento == date(1990, 5, 17)
        assert persona.email == "juan@test.com"

    def test_persona_sin_email(self) -> None:
        """Una Persona puede no tener email."""
        persona = Persona(
            id=uuid4(),
            nombre="María",
            apellido="García",
            documento=Documento(tipo=TipoDocumento.DNI, numero="87654321"),
            fecha_nacimiento=date(1985, 10, 20),
            email=None,
        )
        assert persona.email is None

    @pytest.mark.req("FEAT-000:REQ-01.8")
    def test_repr_no_contiene_datos_personales(self) -> None:
        """__repr__ no expone datos de la persona."""
        persona = Persona(
            id=UUID("aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"),
            nombre="Juan",
            apellido="Pérez",
            documento=Documento(tipo=TipoDocumento.DNI, numero="99999999"),
            fecha_nacimiento=date(1990, 5, 17),
            email="secreto@test.com",
        )
        repr_str = repr(persona)
        assert "Juan" not in repr_str
        assert "Pérez" not in repr_str
        assert "99999999" not in repr_str
        assert "1990" not in repr_str
        assert "secreto" not in repr_str
        assert "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee" in repr_str


class TestExigirMayoriaDeEdad:
    """Tests de la función exigir_mayoria_de_edad."""

    @pytest.mark.req("FEAT-000:REQ-01.1")
    def test_mayor_de_18_anos(self) -> None:
        """Una persona de 18 años cumple la mayoría de edad."""
        nacimiento = date(2000, 1, 15)
        hoy = date(2018, 1, 15)
        # No lanza excepción
        exigir_mayoria_de_edad(nacimiento, hoy)

    @pytest.mark.req("FEAT-000:REQ-01.1")
    def test_mayor_de_25_anos(self) -> None:
        """Una persona de 25 años cumple la mayoría de edad."""
        nacimiento = date(1995, 6, 20)
        hoy = date(2024, 6, 20)
        exigir_mayoria_de_edad(nacimiento, hoy)

    @pytest.mark.req("FEAT-000:REQ-01.5")
    def test_menor_de_18_anos_lanza_error(self) -> None:
        """Una persona de 17 años NO cumple la mayoría de edad."""
        nacimiento = date(2007, 3, 10)
        hoy = date(2024, 3, 10)
        with pytest.raises(PersonaMenorDeEdadError):
            exigir_mayoria_de_edad(nacimiento, hoy)

    @pytest.mark.req("FEAT-000:REQ-01.5")
    def test_17_anos_364_dias_lanza_error(self) -> None:
        """Una persona a un día de cumplir 18 aún es menor."""
        nacimiento = date(2006, 1, 1)
        hoy = date(2023, 12, 31)
        with pytest.raises(PersonaMenorDeEdadError):
            exigir_mayoria_de_edad(nacimiento, hoy)

    @pytest.mark.req("FEAT-000:REQ-01.5")
    def test_fecha_futura_lanza_error(self) -> None:
        """Una fecha de nacimiento futura siempre es menor de edad."""
        nacimiento = date(2030, 1, 1)
        hoy = date(2024, 1, 1)
        with pytest.raises(PersonaMenorDeEdadError):
            exigir_mayoria_de_edad(nacimiento, hoy)

    @pytest.mark.req("FEAT-000:REQ-01.5")
    def test_nacido_29_febrero_cumple_1_marzo(self) -> None:
        """Quien nació el 29 de febrero cumple el 1 de marzo en años no bisiestos."""
        nacimiento = date(2004, 2, 29)  # Año bisiesto
        # En 2022 (no bisiesto), el 28 de febrero aún no cumplió 18
        with pytest.raises(PersonaMenorDeEdadError):
            exigir_mayoria_de_edad(nacimiento, date(2022, 2, 28))
        # El 1 de marzo de 2022 ya cumplió 18
        exigir_mayoria_de_edad(nacimiento, date(2022, 3, 1))

    @pytest.mark.req("FEAT-000:REQ-01.5")
    def test_exactamente_18_anos(self) -> None:
        """El día exacto de los 18 años cumple la mayoría de edad."""
        nacimiento = date(2006, 6, 15)
        hoy = date(2024, 6, 15)
        exigir_mayoria_de_edad(nacimiento, hoy)


class TestErroresDeDominio:
    """Tests de las clases de error de dominio."""

    def test_persona_menor_de_edad_error_herencia(self) -> None:
        """PersonaMenorDeEdadError hereda de AppError."""
        from alta_personas.shared.kernel import AppError

        assert issubclass(PersonaMenorDeEdadError, AppError)

    def test_persona_menor_de_edad_error_atributos(self) -> None:
        """PersonaMenorDeEdadError tiene los atributos correctos."""
        error = PersonaMenorDeEdadError()
        assert error.code == "ENTRADA_INVALIDA"
        assert error.status == 422
        assert error.title == "Entrada inválida."
        assert error.detail == "La entrada no es válida."

    def test_documento_duplicado_error_atributos(self) -> None:
        """DocumentoDuplicadoError tiene los atributos correctos."""
        error = DocumentoDuplicadoError()
        assert error.code == "DOCUMENTO_DUPLICADO"
        assert error.status == 409
        assert error.title == "Documento duplicado."
        assert error.detail == "Ya existe una Persona con ese Documento."
