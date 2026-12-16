"""Archiva evidencia canónica de una corrida de ``sf-gf-feature-delivery``.

Uso:
    python -m scripts.sfgf.archive_workflow_artifacts --feature FEAT-002 --phase setup
    python -m scripts.sfgf.archive_workflow_artifacts --feature FEAT-002 --phase before-review

El script conserva los artefactos bajo ``.kiro/workflow-runs/_archive`` y nunca toca
``.agents/tasks``. ``setup`` retira evidencia de una corrida anterior; ``before-review``
retira la evidencia de la iteración que acaba de terminar para que ambos revisores tengan rutas
canónicas vacías para la iteración siguiente.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from .helpers import find_spec, load_yaml, repo_root

_FASES = frozenset({"setup", "before-review"})
_ITERACION = re.compile(r"^iteration-(\d{3})$")


class ArchiveError(Exception):
    """No se puede archivar evidencia sin salir de la raíz del repositorio."""


def _dentro_de(raiz: Path, ruta: Path) -> None:
    """Rechaza rutas externas y enlaces, incluso en directorios intermedios."""
    raiz_resuelta = raiz.resolve()
    ruta_absoluta = ruta.absolute()
    try:
        partes = ruta_absoluta.relative_to(raiz.absolute()).parts
    except ValueError as exc:
        raise ArchiveError(f"ruta fuera del repositorio: {ruta}") from exc
    actual = raiz
    for parte in partes:
        actual /= parte
        if actual.is_symlink():
            raise ArchiveError(f"no se admite un enlace simbólico: {actual}")
    ruta_resuelta = ruta.resolve()
    if raiz_resuelta != ruta_resuelta and raiz_resuelta not in ruta_resuelta.parents:
        raise ArchiveError(f"ruta fuera del repositorio: {ruta}")


def _destino_libre(destino: Path) -> Path:
    """Devuelve un destino sin colisionar, preservando el nombre de la evidencia."""
    if not destino.exists() and not destino.is_symlink():
        return destino
    indice = 1
    while True:
        candidato = destino.with_name(f"{destino.name}.{indice}")
        if not candidato.exists() and not candidato.is_symlink():
            return candidato
        indice += 1


def _siguiente_iteracion(destino: Path) -> int:
    if not destino.is_dir():
        return 1
    numeros = [
        int(coincidencia.group(1))
        for ruta in destino.iterdir()
        if (coincidencia := _ITERACION.match(ruta.name))
    ]
    return max(numeros, default=0) + 1


def _candidatos(spec: Path, runs: Path, feature_id: str, fase: str) -> list[Path]:
    if fase == "setup":
        return [
            spec / "design-review.json",
            spec / "internal-code-review.json",
            runs / f"{feature_id}-review-a.md",
            runs / f"{feature_id}-review-b.md",
        ]
    return [
        spec / "internal-code-review.json",
        runs / f"{feature_id}-review-a.md",
        runs / f"{feature_id}-review-b.md",
    ]


def archivar(feature_id: str, fase: str) -> list[Path]:
    """Mueve los artefactos canónicos existentes y devuelve sus destinos versionados."""
    if fase not in _FASES:
        raise ArchiveError(f"fase inválida: {fase}")

    raiz = repo_root().resolve()
    spec_original = find_spec(feature_id)
    if spec_original is None:
        raise ArchiveError(f"no existe la spec de {feature_id}")
    _dentro_de(raiz, spec_original)
    spec = spec_original.resolve()

    meta = load_yaml(spec / "feature-meta.yaml")
    version = str((meta.get("lifecycle") or {}).get("spec_version") or "")
    if not version:
        raise ArchiveError("feature-meta.yaml no contiene lifecycle.spec_version")

    runs = raiz / ".kiro" / "workflow-runs"
    archivo_raiz = runs / "_archive" / feature_id / version
    _dentro_de(raiz, archivo_raiz)
    if fase == "before-review":
        archivo_raiz = archivo_raiz / f"iteration-{_siguiente_iteracion(archivo_raiz):03d}"
    else:
        archivo_raiz = archivo_raiz / "setup"

    candidatos = _candidatos(spec, runs, feature_id, fase)
    existentes = [ruta for ruta in candidatos if ruta.exists() or ruta.is_symlink()]
    if not existentes:
        return []

    archivo_raiz.mkdir(parents=True, exist_ok=True)
    _dentro_de(raiz, archivo_raiz)
    destinos: list[Path] = []
    for origen in existentes:
        _dentro_de(raiz, origen)
        if origen.is_symlink() or not origen.is_file():
            raise ArchiveError(f"no se archiva un archivo regular: {origen}")
        destino = _destino_libre(archivo_raiz / origen.name)
        _dentro_de(raiz, destino)
        origen.rename(destino)
        destinos.append(destino)
    return destinos


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0] if __doc__ else None)
    parser.add_argument("--feature", required=True)
    parser.add_argument("--phase", required=True, choices=sorted(_FASES))
    args = parser.parse_args()
    try:
        destinos = archivar(args.feature, args.phase)
    except (ArchiveError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for destino in destinos:
        print(f"[archive] {destino.relative_to(repo_root())}")
    if not destinos:
        print("[archive] sin artefactos canónicos para archivar")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
