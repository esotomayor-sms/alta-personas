"""Identidad de quien firma, derivada del entorno y no escrita a mano.

Orden de confianza:
1. `GITHUB_ACTOR`: la cuenta que dispara un workflow de GitHub Actions (verificada por GitHub).
2. `gh api user`: la cuenta con la que está autenticado `gh` aquí (verificada por GitHub).
3. `git config user.name`: texto libre de la configuración local; no se puede verificar.

Una firma con la tercera fuente queda marcada «(sin verificar)». No es una firma criptográfica: es
la cuenta de GitHub o el nombre de git de quien ejecutó el comando.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import unicodedata
from collections.abc import Callable, Mapping
from dataclasses import dataclass

_MAX = 120


@dataclass(frozen=True)
class Identidad:
    nombre: str
    verificada: bool
    origen: str

    def para_firma(self) -> str:
        return self.nombre if self.verificada else f"{self.nombre} (sin verificar)"


def _valido(texto: str | None) -> str | None:
    if texto is None:
        return None
    limpio = texto.strip()
    if not limpio or len(limpio) > _MAX:
        return None
    if any(unicodedata.category(c) == "Cc" for c in limpio):
        return None
    return limpio


def ejecutar(cmd: list[str]) -> str | None:
    """Salida de un comando, o `None` si no existe, falla o tarda demasiado."""
    if shutil.which(cmd[0]) is None:
        return None
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return proc.stdout if proc.returncode == 0 else None


def resolver(
    env: Mapping[str, str] | None = None,
    comando: Callable[[list[str]], str | None] = ejecutar,
) -> Identidad | None:
    """La identidad de quien ejecuta, o `None` si ninguna fuente sirve."""
    entorno = os.environ if env is None else env
    if nombre := _valido(entorno.get("GITHUB_ACTOR")):
        return Identidad(nombre, True, "GITHUB_ACTOR")
    if nombre := _valido(comando(["gh", "api", "user", "-q", ".login"])):
        return Identidad(nombre, True, "gh")
    if nombre := _valido(comando(["git", "config", "user.name"])):
        return Identidad(nombre, False, "git")
    return None
