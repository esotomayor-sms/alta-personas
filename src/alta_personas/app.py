"""Fábrica de la aplicación. Cada Feature monta acá sus routers."""

from __future__ import annotations

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

from fastapi import FastAPI

# CR-01: Importar tables antes de usar metadata.create_all
# Esto registra las tablas de todos los módulos en metadata
import alta_personas.tables  # noqa: F401
from alta_personas.modules.personas.presentation.router import router as personas_router
from alta_personas.shared.db import crear_engine, crear_sessionmaker, metadata
from alta_personas.shared.kernel import Clock, RelojSistema
from alta_personas.shared.web.correlation import MiddlewareCorrelacion
from alta_personas.shared.web.problem import registrar_handlers

if TYPE_CHECKING:
    from alta_personas.shared.settings import Settings

logger = logging.getLogger("alta_personas")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Gestiona el ciclo de vida de la aplicación."""
    # Crear tablas al iniciar (las tablas ya están registradas por el import arriba)
    engine = app.state.engine
    metadata.create_all(engine)
    logger.info("Aplicación iniciada")

    yield

    # Disponer engine al apagar
    engine.dispose()
    logger.info("Aplicación detenida")


def crear_app(
    settings: Settings | None = None,
    clock: Clock | None = None,
) -> FastAPI:
    """Crea la aplicación FastAPI.

    Args:
        settings: Configuración (si es None, usa Settings.desde_entorno()).
        clock: Reloj (si es None, usa RelojSistema).

    Returns:
        Aplicación FastAPI configurada.
    """
    if settings is None:
        from alta_personas.shared.settings import Settings

        settings = Settings.desde_entorno()

    if clock is None:
        clock = RelojSistema()

    # CR-04: Deshabilitar telemetría nativa de FastAPI
    # https://fastapi.tiangolo.com/advanced/advanced-middleware/
    app = FastAPI(
        title="alta-personas",
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
        redirect_slashes=False,
        lifespan=lifespan,
        # /openapi.json queda expuesto porque lo usa gen_openapi y no contiene secretos ni datos.
    )

    # Guardar engine, sessionmaker y clock en el estado
    engine = crear_engine(settings)
    app.state.engine = engine
    app.state.sessionmaker = crear_sessionmaker(engine)
    app.state.clock = clock

    # Registrar middleware y handlers
    app.add_middleware(MiddlewareCorrelacion)
    registrar_handlers(app)

    # Registrar routers
    app.include_router(personas_router)

    return app
