"""Regenera el bloque "Estado actual" del archivo de progreso (lo que se puede calcular).

Usado por el hook `PostTaskExec` (--generated-only) y por el orquestador al cerrar una wave
(--full).
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
from pathlib import Path
from typing import Any

from .helpers import feature_id_from_branch, find_spec, git, load_yaml, repo_root

MARK_START = "<!-- sfgf:generated:start -->"
MARK_END = "<!-- sfgf:generated:end -->"
_BLOCK_RE = re.compile(rf"{MARK_START}.*?{MARK_END}", re.S)


def _task_status(spec: Path) -> str:
    tasks_path = spec / "tasks.md"
    if not tasks_path.is_file():
        return "sin tasks.md"
    done = 0
    total = 0
    for line in tasks_path.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("- [x]") or line.strip().startswith("- [X]"):
            done += 1
            total += 1
        elif line.strip().startswith("- [ ]"):
            total += 1
    return f"{done}/{total} tareas" if total else "sin tareas"


def _junit_summary(root: Path) -> str:
    junit = root / "junit.xml"
    if not junit.is_file():
        return "sin ejecución reciente"
    import xml.etree.ElementTree as ET

    try:
        raiz = ET.parse(junit).getroot()  # noqa: S314 - junit.xml lo genera pytest en esta máquina
        # pytest emite <testsuites> sin contadores y los <testsuite> adentro; otros runners
        # emiten <testsuite> como raíz. Se suman los <testsuite> en ambos casos.
        suites = [raiz] if raiz.tag == "testsuite" else list(raiz.iter("testsuite"))
        failures = sum(int(s.get("failures", 0)) + int(s.get("errors", 0)) for s in suites)
        tests = sum(int(s.get("tests", 0)) for s in suites)
        return f"{tests - failures}/{tests} OK"
    except (ET.ParseError, ValueError):
        return "junit ilegible"


def _block(feature: str, spec: Path, root: Path) -> str:
    meta = load_yaml(spec / "feature-meta.yaml")
    status = (meta.get("lifecycle") or {}).get("status", "?")
    gate = (meta.get("lifecycle") or {}).get("gate_2_antigravity_validation") or {}
    attempts = gate.get("attempts", 0)
    verdict = gate.get("verdict", "PENDING")
    commit = git(["rev-parse", "--short", "HEAD"])
    lines = [
        MARK_START,
        f"- **Estado**: `{status}`",
        f"- **Tareas**: {_task_status(spec)}",
        f"- **Último commit**: `{commit}`",
        f"- **Tests**: {_junit_summary(root)}",
        f"- **Gate 2**: intento {attempts} — `{verdict}`",
        f"- **Actualizado**: {dt.datetime.now(dt.UTC).isoformat(timespec='seconds')}",
        MARK_END,
    ]
    return "\n".join(lines) + "\n"


_FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.S)
_EJEMPLO_RE = re.compile(r"`\[")  # las filas y líneas de ejemplo de la plantilla van entre `[ ]`


def _ahora() -> str:
    return dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _set_frontmatter(text: str, key: str, value: str) -> str:
    """Reemplaza `key` en el frontmatter; si no hay frontmatter o la clave, no toca nada."""
    match = _FRONTMATTER_RE.match(text)
    if not match:
        return text
    cuerpo = re.sub(
        rf"^{re.escape(key)}:.*$", lambda _: f'{key}: "{value}"', match.group(1), flags=re.M
    )
    return text[: match.start(1)] + cuerpo + text[match.end(1) :]


def _render(template: str, feature: str, spec: Path, meta: dict[str, Any], by: str) -> str:
    """Instancia la plantilla con lo que el tooling ya sabe: sin marcadores ni filas de ejemplo."""
    lifecycle = meta.get("lifecycle") or {}
    text = template.replace(
        "# Progreso — `[FEAT-XXX]`: `[Título de la Feature]`",
        f"# Progreso — `{feature}`: {meta.get('title') or feature}",
    )
    text = text.replace("FEAT-XXX.md (o BUG-XXX.md)", f"{feature}.md")
    text = text.replace("FEAT-XXX-<slug>", spec.name).replace("FEAT-XXX-slug", spec.name)
    text = text.replace("FEAT-XXX", feature)
    text = _set_frontmatter(text, "spec_version", str(lifecycle.get("spec_version", "1.0.0")))
    text = _set_frontmatter(text, "updated_at", _ahora())
    text = _set_frontmatter(text, "updated_by", by)
    # Fuera del bloque generado, las líneas de ejemplo no describen nada de esta Feature.
    partes = _BLOCK_RE.split(text)
    bloques = _BLOCK_RE.findall(text)
    limpias = ["\n".join(ln for ln in p.split("\n") if not _EJEMPLO_RE.search(ln)) for p in partes]
    resultado = limpias[0]
    for bloque, resto in zip(bloques, limpias[1:], strict=True):
        resultado += bloque + resto
    return resultado


def _nuevo(feature: str, spec: Path, root: Path, by: str) -> str:
    plantilla = root / ".kiro" / "progress" / "progress.template.md"
    if plantilla.is_file():
        meta = load_yaml(spec / "feature-meta.yaml")
        return _render(plantilla.read_text(encoding="utf-8"), feature, spec, meta, by)
    return f"# Progreso — `{feature}`\n\n## 1. Estado actual\n\n"


def _update(feature: str, spec: Path, root: Path, *, full: bool = False, by: str = "") -> None:
    path = root / ".kiro" / "progress" / f"{feature}.md"
    text = (
        path.read_text(encoding="utf-8")
        if path.is_file()
        else _nuevo(feature, spec, root, by or "update_progress")
    )
    if MARK_START in text:
        text = _BLOCK_RE.sub(_block(feature, spec, root), text, count=1)
    else:
        text = text.replace(
            "## 1. Estado actual", f"## 1. Estado actual\n{_block(feature, spec, root)}", 1
        )
    meta = load_yaml(spec / "feature-meta.yaml")
    version = (meta.get("lifecycle") or {}).get("spec_version")
    if version:
        text = _set_frontmatter(text, "spec_version", str(version))
    if full:
        text = _set_frontmatter(text, "updated_at", _ahora())
        text = _set_frontmatter(text, "updated_by", by or "update_progress")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--feature")
    parser.add_argument(
        "--generated-only",
        action="store_true",
        help="Solo el bloque generado (comportamiento por defecto; lo usan hooks y workflow)",
    )
    parser.add_argument(
        "--full", action="store_true", help="Regenera también el frontmatter (updated_at/by)"
    )
    parser.add_argument("--by", default="", help="Autor para updated_by (por defecto, el script)")
    args = parser.parse_args()
    feature = args.feature or feature_id_from_branch()
    if not feature:
        return 0
    spec = find_spec(feature)
    if not spec:
        return 0
    root = repo_root()
    _update(feature, spec, root, full=args.full, by=args.by)
    print(f"[progress] estado regenerado para {feature}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
