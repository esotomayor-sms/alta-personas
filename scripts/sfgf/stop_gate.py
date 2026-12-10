"""Gate de cierre de turno (hook `Stop`).

Decide si el agente debe continuar imprimiendo `{"decision":"block","reason":"..."}` y saliendo 0.
- Verifica que el progreso se haya actualizado si cambió código.
- Verifica la fase (wave) con `wave_gate`.
- Evita el loop: tras N bloqueos consecutivos, deja pasar y lo registra.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from .helpers import feature_id_from_branch, find_spec, git, repo_root

MAX_CONSECUTIVE = 3


def _changed_code_since(progress: Path) -> bool:
    """¿Hay código o tests modificados que el progreso todavía no refleja?

    Compara fechas: el progreso al día es el que se tocó después del último cambio de código.
    """
    proc = subprocess.run(
        ["git", "status", "--porcelain"], cwd=repo_root(), capture_output=True, text=True
    )
    changed = [ln[3:].strip() for ln in proc.stdout.splitlines() if ln[3:].strip()]
    code = [p for p in changed if p.startswith(("src/", "tests/"))]
    if not code:
        return False
    if not progress.is_file():
        return True
    return os.path.getmtime(progress) < _newest_mtime(code)


def _newest_mtime(paths: list[str]) -> float:
    root = repo_root()
    mtimes = [root.joinpath(p).stat().st_mtime for p in paths if (root / p).is_file()]
    return max(mtimes) if mtimes else 0.0


def _counter_file(feature: str) -> Path:
    # En un worktree `.git` es un archivo, no una carpeta: el git-dir real lo da git.
    git_dir = Path(git(["rev-parse", "--absolute-git-dir"]))
    return git_dir / "sfgf" / f"{feature}.blocks"


def _bump(feature: str) -> int:
    path = _counter_file(feature)
    path.parent.mkdir(parents=True, exist_ok=True)
    count = int(path.read_text(encoding="utf-8").strip() or 0) if path.is_file() else 0
    count += 1
    path.write_text(str(count), encoding="utf-8")
    return count


def _reset(feature: str) -> None:
    _counter_file(feature).unlink(missing_ok=True)


def _block(reason: str) -> int:
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0


def main() -> int:
    feature = feature_id_from_branch()
    if not feature:
        return 0
    spec = find_spec(feature)
    progress = repo_root() / ".kiro" / "progress" / f"{feature}.md"

    if spec and _changed_code_since(progress):
        if _bump(feature) <= MAX_CONSECUTIVE:
            return _block(
                "Hubo cambios en src/ o tests/ y el archivo de progreso no se actualizó. "
                f"Actualizá .kiro/progress/{feature}.md (próximo paso, decisiones, bitácora)."
            )
    else:
        _reset(feature)

    result = subprocess.run(
        [sys.executable, "-m", "scripts.sfgf.wave_gate", "--mode", "stop"],
        cwd=repo_root(),
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        _reset(feature)
        return 0
    if _bump(feature) <= MAX_CONSECUTIVE:
        return _block(f"Los tests de la fase actual fallan: {result.stderr[-600:]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
