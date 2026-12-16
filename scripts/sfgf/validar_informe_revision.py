"""Valida el formato fail-closed de un informe manual de revisión interna.

Uso:
    python -m scripts.sfgf.validar_informe_revision --report .kiro/workflow-runs/FEAT-review-a.md

Un informe válido es un archivo regular dentro del worktree, sin enlaces simbólicos en su ruta,
y cuya primera línea es exactamente ``Veredicto: APROBADO`` o ``Veredicto: REVISE``.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_VEREDICTOS = frozenset({"Veredicto: APROBADO", "Veredicto: REVISE"})


class InformeRevisionError(ValueError):
    """El informe manual no es evidencia vigente y verificable."""


def _ruta_segura(ruta: Path, worktree: Path) -> Path:
    raiz = worktree.resolve()
    candidata = ruta if ruta.is_absolute() else worktree / ruta
    try:
        partes = candidata.absolute().relative_to(worktree.absolute()).parts
    except ValueError as exc:
        raise InformeRevisionError(f"ruta fuera del worktree: {ruta}") from exc
    actual = worktree
    for parte in partes:
        actual /= parte
        if actual.is_symlink():
            raise InformeRevisionError(f"la ruta contiene un enlace simbólico: {actual}")
    resuelta = candidata.resolve()
    if raiz != resuelta and raiz not in resuelta.parents:
        raise InformeRevisionError(f"ruta fuera del worktree: {ruta}")
    return candidata


def validar(ruta: Path, worktree: Path) -> str:
    """Devuelve el veredicto de un informe actual o falla cerrado."""
    candidata = _ruta_segura(ruta, worktree)
    if not candidata.is_file():
        raise InformeRevisionError(f"el informe no es un archivo regular: {ruta}")
    try:
        primera_linea = candidata.read_text(encoding="utf-8").splitlines()[0]
    except (OSError, UnicodeDecodeError, IndexError) as exc:
        raise InformeRevisionError(
            f"no se puede leer la primera línea del informe: {ruta}"
        ) from exc
    if primera_linea not in _VEREDICTOS:
        raise InformeRevisionError(
            "la primera línea debe ser exactamente `Veredicto: APROBADO` o `Veredicto: REVISE`"
        )
    return primera_linea.removeprefix("Veredicto: ")


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        veredicto = validar(args.report, args.workspace)
    except InformeRevisionError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"[review-report] {args.report}: {veredicto}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
