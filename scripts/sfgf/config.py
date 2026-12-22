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
- `[tool.sfgf.preview]`: cómo se levanta la app para probarla (`scripts.sfgf.preview`): `comando`
  (con `{host}` y `{puerto}`), `salud` (ruta que responde 200), `entorno` (variables; `{base}` es la
  base temporal), `semilla` (`modulo:funcion`, datos ficticios), `compose` (perfil `completo`) y
  `perfil_por_defecto`.
- `gate3_recibos`: prefijo del sistema donde viven los recibos UAT (`--recibo-ref <prefijo>:<id>`).
- `gate3_firmas` y `[tool.sfgf.gate3_identidades]`: archivo `allowed_signers` de SSH y la identidad
  de cada rol; con ellos, `registrar_aceptacion` exige una firma verificable por rol.
- `gate3_firmantes`: lista de los **roles** que firman la aceptación del Gate 3, por ejemplo
  `["Cliente — Responsable de negocio", "Spec Architect"]`. La define cada producto según su
  cliente: el framework no trae roles de ningún dominio. Los nombres de las personas van en el
  recibo UAT, nunca acá.
"""

from __future__ import annotations

import importlib
import re
import tomllib
from dataclasses import dataclass, field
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


def seccion_sfgf() -> dict[str, Any]:
    """`[tool.sfgf]` tal cual (con tablas y listas), o `{}` si no está."""
    pyproject = repo_root() / "pyproject.toml"
    try:
        datos = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"no se pudo leer pyproject.toml: {exc.strerror}") from None
    seccion = datos.get("tool", {}).get("sfgf", {})
    return seccion if isinstance(seccion, dict) else {}


PERFILES = ("ligero", "completo")
_REFERENCIA = re.compile(r"[A-Za-z_][\w.]*:[A-Za-z_]\w*")


@dataclass(frozen=True)
class ConfigPreview:
    comando: str
    salud: str = "/salud"
    entorno: dict[str, str] = field(default_factory=dict)
    semilla: str | None = None
    compose: str | None = None
    perfil_por_defecto: str = "ligero"


def preview_config() -> ConfigPreview:
    """`[tool.sfgf.preview]` validada. Falla cerrado: sin ella no hay preview."""
    ejemplo = (
        '[tool.sfgf.preview]\ncomando = "uvicorn <paquete>.app:crear_app --factory '
        '--host {host} --port {puerto}"'
    )
    valor = seccion_sfgf().get("preview")
    if not isinstance(valor, dict) or not valor:
        raise ConfigError(f"falta la sección [tool.sfgf.preview] en pyproject.toml:\n{ejemplo}")
    comando = valor.get("comando")
    if not isinstance(comando, str) or "{host}" not in comando or "{puerto}" not in comando:
        raise ConfigError("[tool.sfgf.preview] comando tiene que incluir {host} y {puerto}")
    salud = valor.get("salud", "/salud")
    if not isinstance(salud, str) or not salud.startswith("/"):
        raise ConfigError("[tool.sfgf.preview] salud tiene que ser una ruta que empiece con /")
    entorno = valor.get("entorno", {})
    if not isinstance(entorno, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in entorno.items()
    ):
        raise ConfigError("[tool.sfgf.preview] entorno tiene que ser una tabla de textos")
    semilla = valor.get("semilla")
    if semilla is not None and not (isinstance(semilla, str) and _REFERENCIA.fullmatch(semilla)):
        raise ConfigError("[tool.sfgf.preview] semilla tiene que ser modulo:funcion")
    compose = valor.get("compose")
    if compose is not None and not isinstance(compose, str):
        raise ConfigError("[tool.sfgf.preview] compose tiene que ser una ruta")
    perfil = valor.get("perfil_por_defecto", "ligero")
    if perfil not in PERFILES:
        raise ConfigError(f"[tool.sfgf.preview] perfil_por_defecto tiene que ser {PERFILES}")
    return ConfigPreview(
        comando=comando,
        salud=salud,
        entorno=dict(entorno),
        semilla=semilla,
        compose=compose,
        perfil_por_defecto=perfil,
    )


@dataclass(frozen=True)
class ConfigRecibos:
    prefijo: str | None
    firmas: str | None
    identidades: dict[str, str]


def recibos_gate3() -> ConfigRecibos:
    """Sistema de recibos y firmas del Gate 3 (Fase 2b). Todo opcional; si se declara, se exige."""
    sfgf = seccion_sfgf()
    prefijo = sfgf.get("gate3_recibos")
    if prefijo is not None and not (
        isinstance(prefijo, str) and re.fullmatch(r"[a-z][a-z0-9-]*", prefijo)
    ):
        raise ConfigError("[tool.sfgf] gate3_recibos tiene que ser un prefijo en minúsculas")
    firmas = sfgf.get("gate3_firmas")
    if firmas is not None and not isinstance(firmas, str):
        raise ConfigError("[tool.sfgf] gate3_firmas tiene que ser la ruta de un allowed_signers")
    identidades = sfgf.get("gate3_identidades", {})
    if not isinstance(identidades, dict) or not all(
        isinstance(k, str) and isinstance(v, str) and v.strip() for k, v in identidades.items()
    ):
        raise ConfigError(
            "[tool.sfgf.gate3_identidades] tiene que asociar cada rol a una identidad"
        )
    if firmas and not identidades:
        raise ConfigError("[tool.sfgf] gate3_firmas exige [tool.sfgf.gate3_identidades]")
    return ConfigRecibos(prefijo=prefijo, firmas=firmas, identidades=dict(identidades))
