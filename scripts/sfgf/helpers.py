"""Utilidades compartidas por los scripts de operación del piloto SF-GF."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

# Identificador de Feature al comienzo de un segmento de rama, opcionalmente seguido de un slug:
# `FEAT-004` o `FEAT-004-<slug>` (la forma que arma `create_worktree`).
FEATURE_RE = re.compile(r"^((?:FEAT|BUG)-\d{3})(?:-.+)?$")


def repo_root() -> Path:
    return Path.cwd()


def load_yaml(path: Path) -> dict[str, Any]:
    yaml = YAML(typ="safe")
    data: Any = yaml.load(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def write_yaml(path: Path, data: Any) -> None:
    yaml = YAML()
    yaml.preserve_quotes = True
    yaml.width = 120
    with path.open("w", encoding="utf-8") as fh:
        yaml.dump(data, fh)


def git(args: list[str], cwd: Path | None = None) -> str:
    proc = subprocess.run(["git", *args], cwd=cwd or repo_root(), capture_output=True, text=True)
    return proc.stdout.strip()


def current_branch() -> str:
    return git(["rev-parse", "--abbrev-ref", "HEAD"])


def feature_id_from_branch() -> str | None:
    branch = current_branch()
    for part in branch.split("/"):
        if match := FEATURE_RE.match(part):
            return match.group(1)
    return None


def find_spec(feature_id: str) -> Path | None:
    specs = repo_root() / ".kiro" / "specs"
    if not specs.is_dir():
        return None
    for meta in sorted(specs.glob("*/feature-meta.yaml")):
        if load_yaml(meta).get("feature_id") == feature_id:
            return meta.parent
    return None


def spec_dirs() -> list[Path]:
    specs = repo_root() / ".kiro" / "specs"
    return sorted(p for p in specs.glob("*/") if (p / "feature-meta.yaml").is_file())
