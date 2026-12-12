"""Kernel compartido: Clock, AppError y errores de dominio."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import ClassVar, Protocol


class Clock(Protocol):
    """Protocolo para inyección del reloj."""

    def now(self) -> datetime:
        """Retorna el instante actual en UTC (aware)."""
        ...


class RelojSistema:
    """Implementación por defecto del reloj."""

    def now(self) -> datetime:
        """Retorna el instante actual en UTC."""
        return datetime.now(UTC)


class AppError(Exception):
    """Error de aplicación base con código, status y mensajes fijos."""

    code: ClassVar[str]
    status: ClassVar[int]
    title: ClassVar[str]
    detail: ClassVar[str]

    def __init__(self) -> None:
        super().__init__(self.detail)
