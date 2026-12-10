"""Crea el worktree aislado para construir una Feature (los workflows de Kiro no lo hacen).

Uso: python -m scripts.sfgf.create_worktree --feature FEAT-002 [--push]

El worktree lo crea la persona, ANTES de abrir Kiro; el workflow lo verifica, no lo crea. Kiro
tiene que estar abierto sobre el worktree cuando se lanza el workflow.

- Se ejecuta desde la rama principal del repo (la que tiene la spec aprobada y mergeada).
- La ruta es `../worktrees/<proyecto>/<FEAT-XXX>`: dos proyectos hermanos no colisionan.
- No empuja nada: la rama se sube solo con `--push`.
- Al terminar imprime las cuatro entradas del workflow y cómo abrir Kiro.

Origen: el tooling del piloto. Cambios: rama principal detectada
(main o master), ruta con el proyecto, `--push` explícito, salida completa y errores claros.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from .helpers import find_spec, load_yaml, repo_root

_PRINCIPALES = ("main", "master")


def _git(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)


def rama_principal(root: Path) -> str | None:
    """La rama por defecto: `origin/HEAD` si existe; si no, `main` o `master`, la que haya."""
    proc = _git(["symbolic-ref", "--short", "refs/remotes/origin/HEAD"], root)
    if proc.returncode == 0 and proc.stdout.strip():
        return proc.stdout.strip().removeprefix("origin/")
    for candidata in _PRINCIPALES:
        if (
            _git(["show-ref", "--verify", "--quiet", f"refs/heads/{candidata}"], root).returncode
            == 0
        ):
            return candidata
    return None


def _worktree_de_la_rama(root: Path, rama: str) -> str | None:
    """Ruta del worktree que tiene checkeada `rama`, si hay alguno."""
    salida = _git(["worktree", "list", "--porcelain"], root).stdout
    ruta = None
    for linea in salida.splitlines():
        if linea.startswith("worktree "):
            ruta = linea.removeprefix("worktree ")
        elif linea == f"branch refs/heads/{rama}":
            return ruta
    return None


def _explicar_rama_existente(root: Path, rama: str) -> str:
    ultimo = _git(["log", "-1", "--format=%h %s", rama], root).stdout.strip()
    lineas = [f"error: la rama {rama} ya existe (último commit: {ultimo})."]
    worktree = _worktree_de_la_rama(root, rama)
    if worktree:
        lineas.append(f"  La usa el worktree {worktree}: si quedó de una corrida anterior,")
        lineas.append(f"  quitalo con: git worktree remove {worktree}")
    lineas.append(f"  Para empezar de cero, borrá la rama con: git branch -d {rama}")
    lineas.append("  Si en cambio querés retomar ese trabajo, abrí Kiro sobre ese worktree.")
    return "\n".join(lineas)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--feature", required=True)
    parser.add_argument(
        "--push", action="store_true", help="sube la rama a origin (por defecto no se empuja nada)"
    )
    args = parser.parse_args()
    feature = args.feature
    root = repo_root()

    spec = find_spec(feature)
    if not spec:
        print(f"error: no existe la spec de {feature} en la rama actual", file=sys.stderr)
        return 2
    principal = rama_principal(root)
    actual = _git(["rev-parse", "--abbrev-ref", "HEAD"], root).stdout.strip()
    if principal is None or actual != principal:
        esperada = principal or "main/master"
        print(
            f"error: ejecutá este script desde la rama principal ({esperada}), con la spec "
            f"mergeada; estás en {actual}",
            file=sys.stderr,
        )
        return 2
    if args.push and "origin" not in _git(["remote"], root).stdout.split():
        print("error: --push pide un remoto 'origin' y este repositorio no tiene", file=sys.stderr)
        return 2

    estado = (load_yaml(spec / "feature-meta.yaml").get("lifecycle") or {}).get("status")
    if estado != "SPEC_APPROVED":
        print(
            f"AVISO: {feature} está en {estado}; el workflow exige SPEC_APPROVED con el contrato "
            "congelado (set_status --to SPEC_APPROVED).",
            file=sys.stderr,
        )

    slug = spec.name.removeprefix(f"{feature}-")
    rama = f"feat/{feature}-{slug}"
    destino = root.parent / "worktrees" / root.name / feature
    if _git(["show-ref", "--verify", "--quiet", f"refs/heads/{rama}"], root).returncode == 0:
        print(_explicar_rama_existente(root, rama), file=sys.stderr)
        return 2
    if destino.exists():
        print(
            f"error: ya existe {destino}. Si es un worktree viejo: git worktree remove {destino}",
            file=sys.stderr,
        )
        return 2

    proc = _git(["worktree", "add", "-b", rama, str(destino)], root)
    if proc.returncode != 0:
        print(f"error: git worktree add falló: {proc.stderr.strip()}", file=sys.stderr)
        return 2
    if args.push:
        push = _git(["push", "-u", "origin", rama], root)
        if push.returncode != 0:
            print(
                f"error: el worktree se creó, pero el push falló: {push.stderr.strip()}",
                file=sys.stderr,
            )
            return 2

    spec_dir = spec.relative_to(root).as_posix()
    print(f"[worktree] {destino} (rama {rama}, desde {principal})")
    print()
    print("Entradas del workflow sf-gf-feature-delivery:")
    print(f"  feature_id: {feature}")
    print(f"  spec_dir: {spec_dir}")
    print(f"  worktree_path: {destino}")
    print(f"  progress_path: .kiro/progress/{feature}.md")
    print()
    print("Próximos pasos:")
    print("  1. Abrir Kiro sobre el worktree como carpeta raíz (un solo root) y confiar en el")
    print("     workspace, para que cargue el steering, los hooks y el workflow de esa carpeta:")
    print(f"       IDE: abrí la carpeta {destino}")
    print(f"       CLI: cd {destino} && kiro-cli")
    print("  2. Lanzar el workflow sf-gf-feature-delivery con las cuatro entradas de arriba.")
    print("  3. El progreso se crea al iniciar el workflow.")
    if not args.push:
        print("  (No se empujó nada: usá --push si querés subir la rama a origin.)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
