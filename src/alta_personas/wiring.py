"""Composición de dependencias: arma los servicios con sus repositorios."""

from __future__ import annotations

from collections.abc import Generator
from typing import TYPE_CHECKING

from fastapi import Request

from alta_personas.modules.personas.application.alta_persona import AltaPersona
from alta_personas.modules.personas.infrastructure.repositorio_sql import RepositorioPersonasSQL

if TYPE_CHECKING:
    from alta_personas.shared.kernel import Clock


def obtener_alta_persona(request: Request) -> Generator[AltaPersona, None, None]:
    """Obtiene el caso de uso AltaPersona con su repositorio.

    Args:
        request: Petición HTTP.

    Yields:
        AltaPersona configurado con repositorio y clock.
    """
    session = request.app.state.sessionmaker()
    clock: Clock = request.app.state.clock
    repositorio = RepositorioPersonasSQL(session)

    try:
        yield AltaPersona(repositorio, clock)
    finally:
        session.close()
