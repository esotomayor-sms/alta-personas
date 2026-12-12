# Spec: FEAT-000 | Req: REQ-01.1-REQ-01.10 | Property: PROP-01 to PROP-05
"""Property-Based Tests para el Alta de Persona."""

from __future__ import annotations

import secrets
from datetime import date, timedelta
from typing import Any

import pytest
from hypothesis import example, given
from hypothesis import settings as hypothesis_settings
from hypothesis import strategies as st

# Los tests se escribirán en Wave 2 - fase RED
# Por ahora, marcadores de pytest para que recolecten

pytestmark = pytest.mark.prop("FEAT-000:PROP-01")


# Estrategias de generación


def st_nombre() -> st.SearchStrategy[str]:
    """Genera nombres válidos de 1 a 100 code points sin categoría C*."""
    return st.text(
        alphabet=st.characters(exclude_categories=("C",)),
        min_size=1,
        max_size=100,
    ).filter(lambda s: not s.isspace())


def st_dni_numero() -> st.SearchStrategy[str]:
    """Genera números de DNI válidos: 7 u 8 dígitos sin cero inicial."""
    return st.one_of(
        st.integers(10_000_000, 99_999_999).map(str),  # 8 dígitos
        st.integers(1_000_000, 9_999_999).map(str),  # 7 dígitos
    )


def st_pasaporte_numero() -> st.SearchStrategy[str]:
    """Genera números de pasaporte válidos: 6 a 9 caracteres alfanuméricos."""
    return st.text(
        alphabet=st.characters(whitelist_categories=("Lu", "Nd")),
        min_size=6,
        max_size=9,
    )


def st_email() -> st.SearchStrategy[str | None]:
    """Genera emails válidos o ausentes."""
    # Email simple: parte_local@dominio
    parte = st.text(
        alphabet=st.characters(exclude_categories=("C", "Z")),
        min_size=1,
        max_size=126,
    ).filter(lambda s: "@" not in s and " " not in s)

    email = st.builds(
        lambda local, dom: f"{local}@{dom}",
        parte,
        parte,
    ).filter(lambda e: len(e) <= 254)

    return st.one_of(st.none(), email)


def st_fecha_nacimiento_valida(hoy: date) -> st.SearchStrategy[date]:
    """Genera fechas de nacimiento válidas (mayores o iguales a 1900-01-01)."""
    fecha_minima = date(1900, 1, 1)
    # Para que sea mayor de edad, debe haber nacido al menos hace 18 años
    fecha_maxima_mayor = hoy - timedelta(days=18 * 365 + 4)  # ~18 años con bisiestos
    return st.dates(min_value=fecha_minima, max_value=fecha_maxima_mayor)


def st_hoy() -> st.SearchStrategy[date]:
    """Genera fechas 'hoy' entre 1950-01-01 y 2100-12-31."""
    return st.dates(min_value=date(1950, 1, 1), max_value=date(2100, 12, 31))


# Tests de PROP-01: Ida y vuelta del Alta válida


class TestProp01IdaVuelta:
    """PROP-01: Para cualquier Entrada de Alta válida con mayoría de edad, el Alta responde 201."""

    @pytest.mark.prop("FEAT-000:PROP-01")
    @pytest.mark.req("FEAT-000:REQ-01.1")
    @given(
        nombre=st_nombre(),
        apellido=st_nombre(),
        tipo_documento=st.just("DNI"),
        numero_documento=st_dni_numero(),
        fecha_nacimiento=st.dates(min_value=date(1950, 1, 1), max_value=date(2005, 12, 31)),
        email=st_email(),
        hoy=st_hoy(),
    )
    @example(
        nombre="Juan",
        apellido="Pérez",
        tipo_documento="DNI",
        numero_documento="12345678",
        fecha_nacimiento=date(1990, 5, 17),
        email="test@test.com",
        hoy=date(2024, 1, 1),
    )
    @hypothesis_settings(max_examples=10)
    def test_alta_valida_responde_201(
        self,
        nombre: str,
        apellido: str,
        tipo_documento: str,
        numero_documento: str,
        fecha_nacimiento: date,
        email: str | None,
        hoy: date,
    ) -> None:
        """PROP-01: Una entrada válida con mayoría de edad responde 201."""
        # Placeholder - implementar en Wave 2
        raise NotImplementedError("Implementar en Wave 2")


# Tests de PROP-02: Unicidad del Documento


class TestProp02UnicidadDocumento:
    """PROP-02: Para cualquier secuencia de Altas con Documentos repetidos, responde 409."""

    @pytest.mark.prop("FEAT-000:PROP-02")
    @pytest.mark.req("FEAT-000:REQ-01.2")
    @given(
        altas=st.lists(
            st.builds(
                dict,
                nombre=st_nombre(),
                apellido=st_nombre(),
                tipo_documento=st.just("DNI"),
                numero_documento=st_dni_numero(),
                fecha_nacimiento=st.dates(min_value=date(1950, 1, 1), max_value=date(2005, 12, 31)),
                email=st_email(),
            ),
            min_size=1,
            max_size=20,
        ),
    )
    @hypothesis_settings(max_examples=10)
    def test_documento_duplicado_responde_409(self, altas: list[dict[str, Any]]) -> None:
        """PROP-02: Una entrada con documento existente responde 409."""
        # Placeholder - implementar en Wave 2
        raise NotImplementedError("Implementar en Wave 2")


# Tests de PROP-03: Frontera de Mayoría de edad


class TestProp03MayoriaEdad:
    """PROP-03: El Alta responde 201 solo si la persona tiene 18 años o más."""

    @pytest.mark.prop("FEAT-000:PROP-03")
    @pytest.mark.req("FEAT-000:REQ-01.1")
    @pytest.mark.req("FEAT-000:REQ-01.3")
    @given(
        fecha_nacimiento=st.dates(min_value=date(1900, 1, 1), max_value=date(9999, 12, 31)),
        hoy=st_hoy(),
    )
    @example(
        fecha_nacimiento=date(2004, 2, 29),  # Nacido 29 feb en año bisiesto
        hoy=date(2022, 2, 28),  # Año no bisiesto, aún no cumple 18
    )
    @example(
        fecha_nacimiento=date(2006, 2, 28),
        hoy=date(2024, 2, 28),  # Cumple 18 exactamente
    )
    @example(
        fecha_nacimiento=date(9999, 12, 31),  # Siempre menor de edad
        hoy=date(9999, 12, 31),
    )
    @hypothesis_settings(max_examples=10)
    def test_mayoria_edad_frontera(
        self,
        fecha_nacimiento: date,
        hoy: date,
    ) -> None:
        """PROP-03: El umbral de mayoría de edad se calcula correctamente."""
        # Oráculo: calcular el umbral de 18 años
        # Si fecha_nacimiento.year + 18 > 9999, nunca cumple 18
        # Placeholder - implementar en Wave 2
        raise NotImplementedError("Implementar en Wave 2")


# Tests de PROP-04: Rechazo sin mutación ni reflexión


class TestProp04RechazoSinMutacion:
    """PROP-04: Entradas inválidas responden 422 sin persistir cambios ni reflejar datos."""

    @pytest.mark.prop("FEAT-000:PROP-04")
    @pytest.mark.req("FEAT-000:REQ-01.5")
    @pytest.mark.req("FEAT-000:REQ-01.6")
    @pytest.mark.req("FEAT-000:REQ-01.7")
    @given(
        # Generar entradas inválidas de diferentes tipos
        entrada_invalida=st.one_of(
            # Clave extra
            st.builds(
                dict,
                nombre=st_nombre(),
                apellido=st_nombre(),
                tipo_documento=st.just("DNI"),
                numero_documento=st_dni_numero(),
                fecha_nacimiento=st.just("1990-01-01"),
                email=st_email(),
                clave_extra=st.just("MRK" + secrets.token_hex(8)),
            ),
            # Tipo de documento inválido
            st.builds(
                dict,
                nombre=st_nombre(),
                apellido=st_nombre(),
                tipo_documento=st.just("dni"),  # Minúsculas, inválido
                numero_documento=st_dni_numero(),
                fecha_nacimiento=st.just("1990-01-01"),
                email=st_email(),
            ),
        ),
    )
    @hypothesis_settings(max_examples=10)
    def test_entrada_invalida_responde_422(
        self,
        entrada_invalida: dict[str, Any],
    ) -> None:
        """PROP-04: Una entrada inválida responde 422 sin persistir."""
        # Placeholder - implementar en Wave 2
        raise NotImplementedError("Implementar en Wave 2")


# Tests de PROP-05: Datos de la Persona fuera de logs y errores


class TestProp05DatosPersonalesFueraLogs:
    """PROP-05: Los datos de la persona no aparecen en logs ni respuestas de error."""

    @pytest.mark.prop("FEAT-000:PROP-05")
    @pytest.mark.req("FEAT-000:REQ-01.8")
    @pytest.mark.req("FEAT-000:REQ-01.9")
    @pytest.mark.req("FEAT-000:REQ-01.10")
    @given(
        nombre=st.builds(
            lambda m: f"Nom{m}",
            st.text(
                min_size=8, max_size=8, alphabet=st.characters(whitelist_categories=("Ll", "Nd"))
            ),
        ),
        apellido=st.builds(
            lambda m: f"Ape{m}",
            st.text(
                min_size=8, max_size=8, alphabet=st.characters(whitelist_categories=("Ll", "Nd"))
            ),
        ),
        numero_documento=st_dni_numero(),
        email=st.builds(
            lambda m: f"email_{m}@test.com",
            st.text(
                min_size=8, max_size=8, alphabet=st.characters(whitelist_categories=("Ll", "Nd"))
            ),
        ),
    )
    @hypothesis_settings(max_examples=10)
    def test_datos_no_aparecen_en_logs_ni_errores(
        self,
        nombre: str,
        apellido: str,
        numero_documento: str,
        email: str,
    ) -> None:
        """PROP-05: Los datos personales no aparecen en logs ni respuestas de error."""
        # Placeholder - implementar en Wave 2
        raise NotImplementedError("Implementar en Wave 2")
