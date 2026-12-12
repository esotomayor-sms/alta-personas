"""DTOs de aplicación: DatosAlta (comando) y PersonaDTO (respuesta)."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from alta_personas.modules.personas.domain.persona import TipoDocumento


class DatosAlta:
    """Comando de entrada para el caso de uso AltaPersona.

    No es un modelo Pydantic: el caso de uso recibe datos ya validados.
    """

    __slots__ = (
        "nombre",
        "apellido",
        "tipo_documento",
        "numero_documento",
        "fecha_nacimiento",
        "email",
    )

    def __init__(
        self,
        nombre: str,
        apellido: str,
        tipo_documento: TipoDocumento,
        numero_documento: str,
        fecha_nacimiento: date,
        email: str | None,
    ) -> None:
        self.nombre = nombre
        self.apellido = apellido
        self.tipo_documento = tipo_documento
        self.numero_documento = numero_documento
        self.fecha_nacimiento = fecha_nacimiento
        self.email = email


class PersonaDTO(BaseModel):
    """DTO de respuesta para una persona creada."""

    model_config = ConfigDict(strict=True)

    id: str
    nombre: Annotated[str, Field(max_length=100)]
    apellido: Annotated[str, Field(max_length=100)]
    tipo_documento: str
    numero_documento: Annotated[str, Field(max_length=9)]
    fecha_nacimiento: date
    email: str | None
