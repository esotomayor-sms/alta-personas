"""Caso de uso: AltaPersona."""

from __future__ import annotations

from datetime import UTC
from typing import TYPE_CHECKING
from uuid import uuid4

from alta_personas.modules.personas.application.dto import DatosAlta, PersonaDTO
from alta_personas.modules.personas.domain.persona import (
    Documento,
    Persona,
    exigir_mayoria_de_edad,
)

if TYPE_CHECKING:
    from alta_personas.modules.personas.domain.ports import RepositorioPersonas
    from alta_personas.shared.kernel import Clock


class AltaPersona:
    """Caso de uso para dar de alta una persona."""

    def __init__(self, repositorio: RepositorioPersonas, clock: Clock) -> None:
        self._repositorio = repositorio
        self._clock = clock

    def ejecutar(self, datos: DatosAlta) -> PersonaDTO:
        """Ejecuta el alta de una persona.

        Args:
            datos: Datos de la persona a dar de alta.

        Returns:
            PersonaDTO con los datos de la persona creada.

        Raises:
            PersonaMenorDeEdadError: Si la persona es menor de edad.
            DocumentoDuplicadoError: Si ya existe una persona con ese documento.
        """
        # Obtener hoy desde el clock
        hoy = self._clock.now().astimezone(UTC).date()

        # Verificar mayoría de edad
        exigir_mayoria_de_edad(datos.fecha_nacimiento, hoy)

        # Crear la persona
        persona = Persona(
            id=uuid4(),
            nombre=datos.nombre,
            apellido=datos.apellido,
            documento=Documento(
                tipo=datos.tipo_documento,
                numero=datos.numero_documento,
            ),
            fecha_nacimiento=datos.fecha_nacimiento,
            email=datos.email,
        )

        # Intentar agregar y confirmar
        try:
            self._repositorio.agregar(persona)
            self._repositorio.confirmar()
        except Exception:
            self._repositorio.revertir()
            raise

        # Devolver DTO
        return PersonaDTO(
            id=str(persona.id),
            nombre=persona.nombre,
            apellido=persona.apellido,
            tipo_documento=persona.documento.tipo.value,
            numero_documento=persona.documento.numero,
            fecha_nacimiento=persona.fecha_nacimiento,
            email=persona.email,
        )
