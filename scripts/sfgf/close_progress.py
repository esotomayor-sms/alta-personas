"""Cierre de una Feature: verifica que las decisiones D-XX estén promovidas a `design.md`.

Si lo están, archiva el progreso.

Se ejecuta al liberar (merge a main). Salida 0 = OK, 1 = decisiones sin promover o el
archivo de esa versión ya existe.

El progreso se archiva como `FEAT-XXX@<spec_version>.md`: una Feature reabierta por un Change
Request vuelve a tener `.kiro/progress/FEAT-XXX.md`, y archivarlo con el mismo nombre pisaba la
historia de la versión anterior (en Linux `rename` reemplaza el destino sin avisar).
"""

from __future__ import annotations

import argparse
import re
import sys

from .helpers import find_spec, load_yaml, repo_root

# `D-01`, `D-1` o `D1`: se normalizan a `D-01`. Antes solo se reconocía `D-01`, y un progreso con
# `D1`…`D15` se archivaba sin promover ninguna decisión.
_DECISION_IDS = re.compile(r"\bD-?(\d{1,3})\b")


def _ids(texto: str) -> set[str]:
    return {f"D-{int(n):02d}" for n in _DECISION_IDS.findall(texto)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--feature", required=True)
    args = parser.parse_args()
    feature = args.feature
    spec = find_spec(feature)
    if not spec:
        print(f"error: no se encontró la spec de {feature}", file=sys.stderr)
        return 2
    progress = repo_root() / ".kiro" / "progress" / f"{feature}.md"
    if not progress.is_file():
        return 0
    design = spec / "design.md"
    decisions = _ids(progress.read_text(encoding="utf-8"))
    design_text = design.read_text(encoding="utf-8") if design.is_file() else ""
    missing = decisions - _ids(design_text)
    if missing:
        print(
            f"error: decisiones sin promover a design.md: {', '.join(sorted(missing))}",
            file=sys.stderr,
        )
        return 1
    version = (load_yaml(spec / "feature-meta.yaml").get("lifecycle") or {}).get("spec_version")
    archive = repo_root() / ".kiro" / "progress" / "_archive"
    destino = archive / f"{feature}@{version or 'sin-version'}.md"
    if destino.exists():
        print(
            f"error: ya existe {destino.relative_to(repo_root())}: no se pisa la historia de esa "
            "versión. Si es un cierre repetido, renombrá o quitá el archivo viejo a mano.",
            file=sys.stderr,
        )
        return 1
    archive.mkdir(parents=True, exist_ok=True)
    progress.rename(destino)
    print(f"[progress] {feature} archivado como {destino.name} tras promover decisiones.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
