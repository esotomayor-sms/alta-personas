"""Metadata de SQLAlchemy y fábrica de engine/sesiones."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

if TYPE_CHECKING:
    from sqlalchemy import Engine

    from alta_personas.shared.settings import Settings

logger = logging.getLogger("alta_personas")

# Metadata global para todas las tablas
metadata = MetaData()


def crear_engine(settings: Settings) -> Engine:
    """Crea el engine de SQLAlchemy.

    Args:
        settings: Configuración con la URL de la base de datos.

    Returns:
        Engine configurado.

    Raises:
        ConfiguracionInvalida: Si la URL es inválida.
    """
    from alta_personas.shared.settings import ConfiguracionInvalida

    url = settings.database_url.get_secret_value()

    # Verificar que sea sqlite
    if not url.startswith("sqlite:"):
        raise ConfiguracionInvalida("La URL de base de datos debe comenzar con 'sqlite:'") from None

    # Configuración especial para SQLite en memoria (tests)
    kwargs: dict[str, Any] = {}
    if url == "sqlite://":
        kwargs["connect_args"] = {"check_same_thread": False}
        kwargs["poolclass"] = StaticPool

    try:
        engine = create_engine(
            url,
            echo=False,
            hide_parameters=True,
            **kwargs,
        )
    except Exception:
        raise ConfiguracionInvalida("URL de base de datos inválida") from None

    return engine


def crear_sessionmaker(engine: Engine) -> sessionmaker[Session]:
    """Crea una fábrica de sesiones.

    Args:
        engine: Engine de SQLAlchemy.

    Returns:
        sessionmaker configurado.
    """
    return sessionmaker(bind=engine, class_=Session, autoflush=False, expire_on_commit=False)
