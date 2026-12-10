"""Lint y formato del archivo recién guardado (lo recibe por STDIN desde un hook `PostFileSave`).

Salida 0 = OK. Si quedan violaciones, imprime a stderr y sale 1.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from .helpers import repo_root


def _changed_paths(event: dict[str, Any]) -> list[str]:
    paths: list[str] = []
    for key in ("path", "file", "filePath", "absolutePath"):
        value = event.get(key)
        if isinstance(value, str) and value.endswith(".py"):
            paths.append(value)
    return paths or [event.get("path", "")]


def main() -> int:
    raw = sys.stdin.read()
    event = json.loads(raw) if raw.strip() else {}
    paths = _changed_paths(event)
    if not paths or not paths[0].endswith(".py"):
        return 0
    files = [p for p in paths if Path(p).is_file()]
    if not files:
        return 0
    # Se ejecuta por su efecto (arregla el archivo); el resultado que importa es el chequeo final.
    subprocess.run(
        ["uv", "run", "ruff", "check", "--fix", *files],
        cwd=repo_root(),
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["uv", "run", "ruff", "format", *files], cwd=repo_root(), capture_output=True, text=True
    )
    check = subprocess.run(
        ["uv", "run", "ruff", "check", *files], cwd=repo_root(), capture_output=True, text=True
    )
    if check.returncode != 0:
        sys.stderr.write(check.stdout + "\n" + check.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
