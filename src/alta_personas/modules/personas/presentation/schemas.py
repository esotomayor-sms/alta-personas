"""Esquemas de entrada para la API de personas."""

from __future__ import annotations

import re
import unicodedata
from datetime import date
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# Expresión regular contractual para email (requirements.md §1.1)
_REGEX_EMAIL = re.compile(r"\A[^@\s]+@[^@\s]+\Z")

# Fecha mínima para fecha_nacimiento (requirements.md §1.1)
_FECHA_MINIMA = date(1900, 1, 1)


class EntradaAltaPersona(BaseModel):
    """Esquema de entrada para el alta de persona."""

    model_config = ConfigDict(extra="forbid", strict=True)

    nombre: Annotated[str, Field(min_length=1, max_length=100)]
    apellido: Annotated[str, Field(min_length=1, max_length=100)]
    tipo_documento: Literal["DNI", "PASAPORTE"]
    numero_documento: Annotated[str, Field(min_length=6, max_length=9)]
    fecha_nacimiento: Annotated[str, Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")]
    email: str | None = None  # None solo por omisión; null explícito es inválido

    @model_validator(mode="before")
    @classmethod
    def validar_email_no_null(cls, data: Any) -> Any:
        """Rechaza null explícito en email; ausente es válido."""
        if isinstance(data, dict):
            # Si email está presente con valor null, es inválido
            if "email" in data and data["email"] is None:
                raise ValueError("email no puede ser null; omita el campo si no tiene email")
        return data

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

    @field_validator("email")
    @classmethod
    def validar_email(cls, v: str | None) -> str | None:
        """Valida el email según la expresión contractual."""
        # None por omisión es válido; null explícito ya fue rechazado por model_validator
        if v is None:
            return None
        if len(v) > 254:
            raise ValueError("Email demasiado largo")
        if not _REGEX_EMAIL.fullmatch(v):
            raise ValueError("Email inválido")
        return v

    @field_validator("fecha_nacimiento")
    @classmethod
    def validar_fecha_nacimiento(cls, v: str) -> str:
        """Valida que la fecha sea válida y >= 1900-01-01."""
        try:
            # Usar date.fromisoformat como exige el contrato
            fecha = date.fromisoformat(v)
        except ValueError as exc:
            raise ValueError("Fecha de nacimiento inválida") from exc

        if fecha < _FECHA_MINIMA:
            raise ValueError("Fecha de nacimiento anterior a 1900-01-01")

        return v
