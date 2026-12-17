"""Genera `_feature-map.md` a partir de los feature-meta.yaml (no se edita a mano).

Salida 0 = OK y archivo generado. Con --check, falla si difiere de lo versionado.
"""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from .helpers import load_yaml, repo_root, spec_dirs

_POINTS = {"XS": 1, "S": 2, "M": 4, "L": 8}


def _gate1(meta: dict[str, Any]) -> str:
    s = (meta.get("lifecycle") or {}).get("gate_1_spec_signoff") or {}
    return "✅" if s.get("client_approved") and s.get("architect_approved") else "—"


def _gate2(meta: dict[str, Any]) -> str:
    g = (meta.get("lifecycle") or {}).get("gate_2_antigravity_validation") or {}
    verdict = g.get("verdict", "PENDING")
    attempts = g.get("attempts", 0)
    return f"{verdict} (intento {attempts})" if verdict != "PENDING" else "—"


def _gate3(meta: dict[str, Any]) -> str:
    s = (meta.get("lifecycle") or {}).get("gate_3_client_uat") or {}
    if not s.get("accepted"):
        return "—"
    return "✅ (delegado)" if s.get("mode") == "delegado" else "✅"


def _puntos(metas: list[tuple[Path, dict[str, Any]]]) -> int:
    return sum(_POINTS.get(str((m.get("sizing") or {}).get("t_shirt")), 0) for _, m in metas)


def _render(metas: list[tuple[Path, dict[str, Any]]]) -> str:
    by_wave: dict[int, list[tuple[Path, dict[str, Any]]]] = defaultdict(list)
    for spec, meta in metas:
        by_wave[meta.get("product_wave", 0)].append((spec, meta))
    lines = [
        "# Mapa Maestro de Features (generado)",
        "",
        "> Regla: `1 Spec == 1 Feature`. Este archivo lo genera `gen_feature_map.py`; "
        "no editar a mano.",
        "",
        "## Resumen",
        f"- Features: **{len(metas)}** · Spec Points: **{_puntos(metas)}**",
        "",
    ]
    for wave in sorted(by_wave):
        lines.append(f"### Product Wave {wave}")
        lines.append("| Feature | Estado | Talla | SP | Gate 1 | Gate 2 | Gate 3 |")
        lines.append("| :--- | :---: | :---: | :---: | :---: | :--- | :---: |")
        for spec, meta in by_wave[wave]:
            sizing = meta.get("sizing") or {}
            lines.append(
                f"| [{meta.get('feature_id')} {meta.get('slug')}](./{spec.name}/) "
                f"| `{(meta.get('lifecycle') or {}).get('status', '?')}` "
                f"| {sizing.get('t_shirt', '?')} | {sizing.get('spec_points', '?')} "
                f"| {_gate1(meta)} | {_gate2(meta)} | {_gate3(meta)} |"
            )
        lines.append("")
    lines.append("## Grafo de dependencias")
    lines.append("```mermaid")
    lines.append("flowchart LR")
    for _, meta in metas:
        fid = str(meta["feature_id"])
        node = f"{fid.replace('-', '')}"
        lines.append(f'    {node}["{fid}: {meta.get("slug", "")}"]')
    for _, meta in metas:
        fid = str(meta["feature_id"])
        node = f"{fid.replace('-', '')}"
        for dep in meta.get("dependencies") or []:
            lines.append(f"    {dep.replace('-', '')} --> {node}")
    lines.append("```")
    lines.append("")
    return "\n".join(lines) + "\n"


class MapaError(Exception):
    """El mapa no se puede generar (por ejemplo, un meta sin `feature_id`)."""


def _contenido() -> str:
    metas = [(spec, load_yaml(spec / "feature-meta.yaml")) for spec in spec_dirs()]
    sin_id = [spec.name for spec, meta in metas if not meta.get("feature_id")]
    if sin_id:
        raise MapaError("falta feature_id en feature-meta.yaml de: " + ", ".join(sin_id))
    return _render(metas)


def regenerar() -> Path:
    """Escribe `.kiro/specs/_feature-map.md` y devuelve su ruta. Lo usan otros scripts."""
    contenido = _contenido()
    destino = repo_root() / ".kiro" / "specs" / "_feature-map.md"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(contenido, encoding="utf-8")
    return destino


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        content = _contenido()
    except MapaError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    target = repo_root() / ".kiro" / "specs" / "_feature-map.md"
    if args.check:
        current = target.read_text(encoding="utf-8") if target.is_file() else ""
        if current != content:
            print(
                "error: _feature-map.md está desactualizado. Ejecutá gen_feature_map.py",
                file=sys.stderr,
            )
            return 1
        return 0
    regenerar()
    print(f"[mapa] {target.relative_to(repo_root())} regenerado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
