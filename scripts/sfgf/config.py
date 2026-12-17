"""Configuración de un producto para el tooling: la sección `[tool.sfgf]` de su `pyproject.toml`.

Es lo único que los scripts saben de un producto. Claves:

- `package`: paquete Python del producto (por ejemplo `mi_producto`).
- `tables`: módulo que registra las tablas en la metadata (por defecto `<package>.tables`).
- `metadata`: dónde está el `MetaData` (por defecto `<package>.shared.db:metadata`).
- `app_factory`: callable sin argumentos que devuelve la app (por defecto
  `<package>.app:crear_app`).
  El callable construye la app con valores efímeros: el tooling no conoce la configuración
  del producto (secretos, base de datos).
- `rama_base`: rama a la que apuntan los PR de las Features (por defecto `main`). Un cambio que
  viene entero de ella después del Gate 2 (actualizar la rama antes de mergear) no invalida el
  Gate 2 aprobado.
- `gate3_firmantes`: lista de los **roles** que firman la aceptación del Gate 3, por ejemplo
  `["Cliente — Responsable de negocio", "Spec Architect"]`. La define cada producto según su
  cliente: el framework no trae roles de ningún dominio. Los nombres de las personas van en el
  recibo UAT, nunca acá.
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


ARQUITECTO = "Spec Architect"


def firmantes_gate3() -> list[str]:
    """Roles que firman el Gate 3 (`[tool.sfgf] gate3_firmantes`).

    Falla cerrado: sin la clave, con un marcador sin completar (`[...]`), con roles repetidos o
    sin el Spec Architect, ningún script del Gate 3 inventa roles por su cuenta.
    """
    pyproject = repo_root() / "pyproject.toml"
    try:
        datos = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"no se pudo leer pyproject.toml: {exc.strerror}") from None
    valor = datos.get("tool", {}).get("sfgf", {}).get("gate3_firmantes")
    ejemplo = 'gate3_firmantes = ["Cliente — <rol del cliente>", "Spec Architect"]'
    if not isinstance(valor, list) or not valor:
        raise ConfigError(f"[tool.sfgf] no declara los roles del Gate 3 ({ejemplo})")
    roles = [r.strip() for r in valor if isinstance(r, str)]
    if len(roles) != len(valor) or any(not r for r in roles):
        raise ConfigError("[tool.sfgf] gate3_firmantes debe ser una lista de textos no vacíos")
    if any("[" in r or "<" in r for r in roles):
        raise ConfigError("[tool.sfgf] gate3_firmantes tiene un marcador sin completar")
    if len(set(roles)) != len(roles):
        raise ConfigError("[tool.sfgf] gate3_firmantes repite un rol")
    if ARQUITECTO not in roles or len(roles) < 2:
        raise ConfigError(
            f"[tool.sfgf] gate3_firmantes debe incluir al {ARQUITECTO} "
            "y al menos un rol del cliente"
        )
    return roles
