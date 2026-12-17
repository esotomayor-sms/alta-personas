"""Puertos (Protocols) del repositorio de personas."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from alta_personas.modules.personas.domain.persona import Persona


class RepositorioPersonas(Protocol):
    """Protocolo para el repositorio de personas."""

    def agregar(self, persona: Persona) -> None:
        """Agrega una persona al repositorio (flush).

        Args:
            persona: La persona a agregar.

        Raises:
            DocumentoDuplicadoError: Si ya existe una persona con el mismo documento.
        """
        ...

    def confirmar(self) -> None:
        """Confirma la transacción (commit)."""
        ...

    def revertir(self) -> None:
        """Revierte la transacción (rollback)."""
        ...
