"""Prueba de arranque: la fábrica de la app se construye. Cada Feature agrega las suyas."""

from __future__ import annotations

from fastapi import FastAPI

from alta_personas.app import crear_app


def test_crear_app_devuelve_una_aplicacion_fastapi() -> None:
    app = crear_app()
    assert isinstance(app, FastAPI)
    assert app.title == "alta-personas"
