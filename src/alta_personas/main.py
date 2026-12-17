"""Punto de entrada de producción."""

from alta_personas.app import crear_app
from alta_personas.shared.settings import Settings

app = crear_app(Settings.desde_entorno())
