"""Esquemas de entrada para la API de personas."""

from __future__ import annotations

import re
import unicodedata
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class EntradaAltaPersona(BaseModel):
    """Esquema de entrada para el alta de persona."""

    model_config = ConfigDict(extra="forbid", strict=True)

    nombre: Annotated[str, Field(min_length=1, max_length=100)]
    apellido: Annotated[str, Field(min_length=1, max_length=100)]
    tipo_documento: Literal["DNI", "PASAPORTE"]
    numero_documento: Annotated[str, Field(min_length=6, max_length=9)]
    fecha_nacimiento: Annotated[str, Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")]
    email: Annotated[str | None, Field(max_length=254)] = None

    @model_validator(mode="after")
    def validar_documento(self) -> EntradaAltaPersona:
        """Valida el formato del número de documento según el tipo."""
        if self.tipo_documento == "DNI":
            if not re.fullmatch(r"[1-9][0-9]{6,7}", self.numero_documento):
                raise ValueError("Número de DNI inválido")
        elif self.tipo_documento == "PASAPORTE":
            if not re.fullmatch(r"[A-Z0-9]{6,9}", self.numero_documento):
                raise ValueError("Número de pasaporte inválido")
        return self

    @field_validator("nombre", "apellido")
    @classmethod
    def validar_sin_blancos(cls, v: str) -> str:
        """Verifica que no sea solo blancos."""
        if v.isspace():
            raise ValueError("No puede ser solo blancos")
        return v

    @field_validator("nombre", "apellido")
    @classmethod
    def validar_sin_control(cls, v: str) -> str:
        """Verifica que no tenga caracteres de control."""
        if any(c for c in v if unicodedata.category(c).startswith("C")):
            raise ValueError("Contiene caracteres de control")
        return v
