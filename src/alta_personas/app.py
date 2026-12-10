"""Fábrica de la aplicación. Cada Feature monta acá sus routers."""

from __future__ import annotations

from fastapi import FastAPI


def crear_app() -> FastAPI:
    return FastAPI(title="alta-personas", version="0.1.0", docs_url=None, redoc_url=None)
