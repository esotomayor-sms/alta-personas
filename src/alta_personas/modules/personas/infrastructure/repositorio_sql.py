"""Repositorio SQL de personas."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from alta_personas.modules.personas.domain.persona import DocumentoDuplicadoError, Persona
from alta_personas.modules.personas.infrastructure.tabla_personas import personas

if TYPE_CHECKING:
    pass


class RepositorioPersonasSQL:
    """Repositorio de personas sobre SQLAlchemy."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def agregar(self, persona: Persona) -> None:
        """Agrega una persona al repositorio.

        Args:
            persona: La persona a agregar.

        Raises:
            DocumentoDuplicadoError: Si ya existe una persona con el mismo documento.
        """
        valores = {
            "id": str(persona.id),
            "nombre": persona.nombre,
            "apellido": persona.apellido,
            "tipo_documento": persona.documento.tipo.value,
            "numero_documento": persona.documento.numero,
            "fecha_nacimiento": persona.fecha_nacimiento,
            "email": persona.email,
        }

        try:
            self._session.execute(personas.insert().values(**valores))
            self._session.flush()
        except IntegrityError as exc:
            # SQLite reporta UNIQUE constraint failed con este mensaje exacto
            # para la restricción uq_personas_documento
            orig_msg = str(exc.orig) if exc.orig else ""
            # Mensaje exacto para (tipo_documento, numero_documento)
            expected = (
                "UNIQUE constraint failed: personas.tipo_documento, personas.numero_documento"
            )
            if orig_msg == expected:
                raise DocumentoDuplicadoError() from None
            # Otros IntegrityError se relanzan (serán 500)
            raise

    def confirmar(self) -> None:
        """Confirma la transacción."""
        self._session.commit()

    def revertir(self) -> None:
        """Revierte la transacción."""
        self._session.rollback()
