"""Auditoría spec-only del Gate 1: formato del archivo y regla que aplica `sign_gate1`.

La auditoría es una segunda opinión independiente sobre el contrato (`requirements.md` y
`design.md`) antes de firmarlo. Puede ejecutarla una sesión de Kiro (`kiro`) o el Gatekeeper en modo
`spec-only` (`gatekeeper`). Cualquiera de las dos deja `auditoria-spec.md` en la carpeta de la spec,
atado al hash de **los dos** archivos del contrato: un cambio posterior en cualquiera lo invalida,
igual que el análisis de requisitos (`registrar_analisis`).

`sign_gate1` solo da por buena la auditoría si el archivo está al día, no deja hallazgos
bloqueantes (CRITICAL o HIGH) abiertos y su evidencia (el informe de la sesión o el reporte del
Gatekeeper) sigue siendo la que se registró.
"""

from __future__ import annotations

import hashlib
import re
import subprocess
from pathlib import Path

from .helpers import repo_root

ARCHIVO = "auditoria-spec.md"
EVIDENCIA = "auditoria-spec-evidencia"  # más la extensión: `.md` (kiro) o `.json` (gatekeeper)
EJECUTORES = ("kiro", "gatekeeper")
COMANDO = "python -m scripts.sfgf.registrar_auditoria_spec"

_SHA_REQUISITOS = re.compile(r"\*\*requirements_sha256\*\*:\s*`([0-9a-f]{64})`")
_SHA_DISENO = re.compile(r"\*\*design_sha256\*\*:\s*`([0-9a-f]{64})`")
_ABIERTOS = re.compile(r"\*\*Hallazgos bloqueantes abiertos\*\*:\s*(\d+)")
_EVIDENCIA = re.compile(r"\*\*Evidencia\*\*:\s*`([^`/\\]+)`\s*\(sha256\s*`([0-9a-f]{64})`\)")


def sha256_de(contenido: bytes) -> str:
    return hashlib.sha256(contenido).hexdigest()


def campo(texto: str, nombre: str) -> str | None:
    """Valor de una línea `- **<nombre>**: <valor>` del archivo, sin los acentos graves."""
    coincidencia = re.search(rf"^- \*\*{re.escape(nombre)}\*\*:\s*(.+)$", texto, re.M)
    return coincidencia.group(1).strip().strip("`") if coincidencia else None


def contenido_en_commit(commit: str, ruta: Path) -> bytes | None:
    """El archivo tal como estaba en `commit`, o `None` si no existía o el commit no existe."""
    relativa = ruta.resolve().relative_to(repo_root().resolve()).as_posix()
    proc = subprocess.run(
        ["git", "show", f"{commit}:{relativa}"],
        cwd=repo_root(),
        capture_output=True,
        check=False,
    )
    return proc.stdout if proc.returncode == 0 else None


def estado_auditoria(spec: Path) -> tuple[bool, str]:
    """¿La auditoría spec-only habilita el Gate 1? Y, si no, por qué."""
    ruta = spec / ARCHIVO
    if not ruta.is_file():
        return False, (
            f"falta {ARCHIVO}: registrala con `{COMANDO}` después de auditar el contrato "
            "(con Kiro o con el Gatekeeper en modo spec-only)"
        )
    texto = ruta.read_text(encoding="utf-8", errors="replace")
    sha_requisitos = _SHA_REQUISITOS.search(texto)
    sha_diseno = _SHA_DISENO.search(texto)
    abiertos = _ABIERTOS.search(texto)
    evidencia = _EVIDENCIA.search(texto)
    if (
        sha_requisitos is None
        or sha_diseno is None
        or abiertos is None
        or evidencia is None
        or campo(texto, "Ejecutor") not in EJECUTORES
    ):
        return False, f"{ARCHIVO} está ilegible: volvé a registrarlo"
    requisitos, diseno = spec / "requirements.md", spec / "design.md"
    if not requisitos.is_file() or not diseno.is_file():
        return False, "faltan requirements.md o design.md: no hay contrato que haya sido auditado"
    if sha_requisitos.group(1) != sha256_de(requisitos.read_bytes()) or sha_diseno.group(
        1
    ) != sha256_de(diseno.read_bytes()):
        return False, (
            "la auditoría es de otra versión del contrato (el hash de requirements.md o de "
            "design.md cambió): volvé a auditar y registrar"
        )
    archivo_evidencia = spec / evidencia.group(1)
    if not archivo_evidencia.is_file() or (
        sha256_de(archivo_evidencia.read_bytes()) != evidencia.group(2)
    ):
        return False, (
            f"la evidencia de la auditoría ({evidencia.group(1)}) falta o cambió desde que se "
            "registró: volvé a registrarla"
        )
    if int(abiertos.group(1)):
        return False, (
            f"la auditoría deja {abiertos.group(1)} hallazgo(s) bloqueante(s) abierto(s): "
            "corregí el contrato y volvé a auditar"
        )
    return True, ""
