"""Configuración de un producto para el tooling: la sección `[tool.sfgf]` de su `pyproject.toml`.

Es lo único que los scripts saben de un producto. Claves:

- `package`: paquete Python del producto (por ejemplo `mi_producto`).
- `tables`: módulo que registra las tablas en la metadata (por defecto `<package>.tables`).
- `metadata`: dónde está el `MetaData` (por defecto `<package>.shared.db:metadata`).
- `app_factory`: callable sin argumentos que devuelve la app (por defecto
  `<package>.app:crear_app`).
  El callable construye la app con valores efímeros: el tooling no conoce la configuración
  del producto (secretos, base de datos).
"""

from __future__ import annotations

import importlib
import tomllib
from typing import Any

from .helpers import repo_root


class ConfigError(Exception):
    """El producto no declara (o declara mal) lo que el tooling necesita."""


def leer_config() -> dict[str, str]:
    """Devuelve `[tool.sfgf]` del `pyproject.toml` del producto."""
    pyproject = repo_root() / "pyproject.toml"
    if not pyproject.is_file():
        raise ConfigError(
            "no existe pyproject.toml en la raíz del producto: declará la sección [tool.sfgf]"
        )
    datos = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    seccion = datos.get("tool", {}).get("sfgf")
    if not isinstance(seccion, dict) or not seccion:
        raise ConfigError(
            "falta la sección [tool.sfgf] en pyproject.toml "
            '(mínimo: package = "<paquete del producto>")'
        )
    return {str(k): str(v) for k, v in seccion.items()}


def paquete(config: dict[str, str]) -> str:
    valor = config.get("package")
    if not valor:
        raise ConfigError('[tool.sfgf] no declara `package` (por ejemplo package = "mi_producto")')
    return valor


def importar_objeto(referencia: str) -> Any:
    """Importa `modulo:atributo` y devuelve el atributo."""
    modulo, separador, atributo = referencia.partition(":")
    if not separador or not modulo or not atributo:
        raise ConfigError(f"referencia inválida {referencia!r}: se espera modulo:atributo")
    try:
        mod = importlib.import_module(modulo)
    except ImportError as exc:
        raise ConfigError(f"no se pudo importar {modulo!r} ({referencia}): {exc}") from exc
    try:
        return getattr(mod, atributo)
    except AttributeError as exc:
        raise ConfigError(f"el módulo {modulo!r} no tiene {atributo!r} ({referencia})") from exc
