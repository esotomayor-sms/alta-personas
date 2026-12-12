"""Entidades de dominio: TipoDocumento, Documento, Persona y errores."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from alta_personas.shared.kernel import AppError

if TYPE_CHECKING:
    pass


class TipoDocumento(StrEnum):
    """Tipos de documento soportados."""

    DNI = "DNI"
    PASAPORTE = "PASAPORTE"


@dataclass(frozen=True)
class Documento:
    """Value object para el documento de identidad."""

    tipo: TipoDocumento
    numero: str


@dataclass(frozen=True)
class Persona:
    """Entidad Persona con datos validados."""

    id: UUID
    nombre: str
    apellido: str
    documento: Documento
    fecha_nacimiento: date
    email: str | None

    def __repr__(self) -> str:
        """Representación sin Datos de la Persona (solo el id)."""
        return f"Persona(id={self.id!r})"


class PersonaMenorDeEdadError(AppError):
    """La persona no cumple la mayoría de edad (18 años)."""

    code = "ENTRADA_INVALIDA"
    status = 422
    title = "Entrada inválida."
    detail = "La entrada no es válida."


class DocumentoDuplicadoError(AppError):
    """Ya existe una persona con ese documento."""

    code = "DOCUMENTO_DUPLICADO"
    status = 409
    title = "Documento duplicado."
    detail = "Ya existe una Persona con ese Documento."


def exigir_mayoria_de_edad(fecha_nacimiento: date, hoy: date) -> None:
    """Verifica que la persona tenga al menos 18 años.

    Args:
        fecha_nacimiento: Fecha de nacimiento de la persona.
        hoy: Fecha actual (UTC).

    Raises:
        PersonaMenorDeEdadError: Si la persona no tiene 18 años cumplidos.
    """
    # Quien nació un 29 de febrero cumple años el 1 de marzo en años no bisiestos
    edad = hoy.year - fecha_nacimiento.year
    # Ajustar si aún no cumplió años este año
    if (hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day):
        edad -= 1

    if edad < 18:
        raise PersonaMenorDeEdadError()
