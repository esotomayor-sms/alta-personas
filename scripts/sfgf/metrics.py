"""Métricas del ciclo SF-GF reconstruidas desde el historial de git y los reportes de los gates.

Fuentes (no se estima nada a mano):
- Historial de cada `feature-meta.yaml`: cada commit deja el estado, la versión del contrato y
  los intentos del Gate 2. De ahí salen las transiciones y los tiempos.
- `validation-report.json` del Gatekeeper (opcional, `--gate <dir>`): veredicto y hallazgos por
  severidad de cada ronda del Gate 1 (modo spec-only) y de cada intento del Gate 2.

Se usa la fecha de autor (un `rebase` reescribe la de commit). Un **ciclo** es el recorrido de una
versión del contrato desde que entra en `SPECIFYING` hasta que
llega a `CLIENT_SHOWCASE` (un Change Request abre un ciclo nuevo).

    uv run python -m scripts.sfgf.metrics --gate ../gate            # escribe docs/metricas/ciclo.md
    uv run python -m scripts.sfgf.metrics --gate ../gate --write    # y la telemetría en las metas
"""

from __future__ import annotations

import argparse
import json
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import yaml

from .helpers import load_yaml, repo_root, spec_dirs, write_yaml

SALIDA = Path("docs/metricas/ciclo.md")
# Avance (valor ganado) por estado, según 04-gestion-de-proyectos-feature-driven.md §6.1.
AVANCE = {
    "SPEC_APPROVED": 0.25,
    "AGENT_BUILDING": 0.25,
    "INDEPENDENT_VALIDATION": 0.25,
    "CLIENT_SHOWCASE": 0.75,
    "RELEASED": 1.0,
}
POSTERIORES_AL_GATE_1 = {"SPEC_APPROVED", "AGENT_BUILDING", "INDEPENDENT_VALIDATION"}
# Dos commits separados por menos que esto se consideran trabajo continuo (tiempo activo).
UMBRAL_ACTIVO = timedelta(hours=2)


@dataclass(frozen=True)
class Foto:
    sha: str
    instante: datetime
    estado: str
    version: str
    intentos_g2: int


@dataclass
class Ciclo:
    version: str
    inicio_spec: datetime
    congelado: datetime | None = None
    showcase: datetime | None = None
    intentos_g2: int = 0
    versiones_spec: list[str] = field(default_factory=list)
    saltos: list[str] = field(default_factory=list)


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def historial(meta: Path) -> list[Foto]:
    rel = meta.relative_to(repo_root()).as_posix()
    fotos = []
    for linea in _git("log", "--reverse", "--format=%H %aI", "--", rel).splitlines():
        sha, instante = linea.split()
        datos = yaml.safe_load(_git("show", f"{sha}:{rel}"))
        lc = datos["lifecycle"]
        fotos.append(
            Foto(
                sha[:7],
                datetime.fromisoformat(instante),
                lc["status"],
                str(lc["spec_version"]),
                int(lc["gate_2_antigravity_validation"]["attempts"]),
            )
        )
    return fotos


def ciclos(fotos: list[Foto]) -> list[Ciclo]:
    resultado: list[Ciclo] = []
    actual: Ciclo | None = None
    anterior: str | None = None
    for f in fotos:
        if f.estado == "SPECIFYING" and (actual is None or actual.showcase is not None):
            actual = Ciclo(version=f.version, inicio_spec=f.instante)
            resultado.append(actual)
        if actual is None:
            anterior = f.estado
            continue
        actual.version = f.version
        if f.estado == "SPECIFYING" and f.version not in actual.versiones_spec and f.version >= "1":
            actual.versiones_spec.append(f.version)
        if actual.congelado is None and (
            f.estado in POSTERIORES_AL_GATE_1 or f.estado == "CLIENT_SHOWCASE"
        ):
            actual.congelado = f.instante
        if anterior == "SPEC_APPROVED" and f.estado == "INDEPENDENT_VALIDATION":
            actual.saltos.append(
                f"{f.sha}: SPEC_APPROVED → INDEPENDENT_VALIDATION sin AGENT_BUILDING"
            )
        if f.estado == "CLIENT_SHOWCASE" and actual.showcase is None:
            actual.showcase, actual.intentos_g2 = f.instante, f.intentos_g2
        anterior = f.estado
    return resultado


def commits_del_repo() -> list[datetime]:
    return sorted(datetime.fromisoformat(x) for x in _git("log", "--format=%aI").split())


def activo(desde: datetime, hasta: datetime, commits: list[datetime]) -> timedelta:
    puntos = [desde, *[c for c in commits if desde < c < hasta], hasta]
    return sum(
        (b - a for a, b in zip(puntos, puntos[1:], strict=False) if b - a < UMBRAL_ACTIVO),
        timedelta(),
    )


def reportes(gate: Path | None) -> list[dict[str, Any]]:
    if gate is None:
        return []
    salida = []
    for p in sorted(gate.rglob("validation-report.json")):
        d = json.loads(p.read_text())
        salida.append(
            {
                "feature": d["feature_id"],
                "version": d["spec_version"],
                "modo": d["mode"],
                "veredicto": d["verdict"],
                "instante": d["timestamp"],
                "preflight": d.get("pre_flight_checks_passed"),
                **d["summary"],
            }
        )
    return sorted(salida, key=lambda r: (r["feature"], r["instante"]))


def _h(td: timedelta | None) -> str:
    return "—" if td is None else f"{td.total_seconds() / 3600:.1f}"


def informe(filas: list[dict[str, Any]], reps: list[dict[str, Any]]) -> str:
    out = [
        "# Métricas del ciclo de prueba",
        "",
        "> Generado por `scripts/sfgf/metrics.py` desde el historial de git de las metas y los "
        "reportes del Gatekeeper. No editar a mano.",
        "",
        "## 1. Ciclos por Feature",
        "",
        "| Feature | Contrato | SP | Rondas Gate 1 | Intentos Gate 2 | Spec (h, total / activo≥) "
        "| Construcción + Gate 2 (h, total / activo≥) | Saltos de estado |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for f in filas:
        out.append(
            f"| `{f['feature']}` | `{f['version']}` | {f['sp']} | {f['rondas_g1']} | "
            f"{f['intentos_g2'] or '—'} | {_h(f['spec'])} / {_h(f['spec_activo'])} | "
            f"{_h(f['build'])} / {_h(f['build_activo'])} | {'; '.join(f['saltos']) or '—'} |"
        )
    out += [
        "",
        "## 2. First-Time Pass Rate del Gate 2 (meta SF-GF ≥ 75 %)",
        "",
        "| Ciclo (versión del contrato) | Features | Aprobadas en el intento 1 | FTPR |",
        "| :--- | :---: | :---: | :---: |",
    ]
    por_version: dict[str, list[dict[str, Any]]] = {}
    for f in filas:
        if f["intentos_g2"]:
            por_version.setdefault(f["version"], []).append(f)
    for version, fs in sorted(por_version.items()):
        primera = sum(1 for f in fs if f["intentos_g2"] == 1)
        out.append(
            f"| `{version}` ({', '.join(f['feature'] for f in fs)}) | {len(fs)} | {primera} | "
            f"{100 * primera / len(fs):.0f} % |"
        )
    sp_total = sum(f["sp_actual"] for f in filas if f["ultimo"])
    ganado = sum(f["sp_actual"] * AVANCE.get(f["estado"], 0) for f in filas if f["ultimo"])
    out += [
        "",
        "## 3. Valor ganado (25 % Gate 1 · 75 % Gate 2 · 100 % Gate 3)",
        "",
        f"**{ganado:.1f} de {sp_total} spec points** ({100 * ganado / sp_total:.0f} %). "
        "Ninguna Feature pasó el Gate 3: el 25 % restante depende de la firma real.",
        "",
    ]
    if reps:
        out += [
            "## 4. Hallazgos por gate",
            "",
            "| Feature | Contrato | Gate | Veredicto | Pre-flight | CRITICAL | HIGH | MEDIUM "
            "| LOW |",
            "| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
        for r in reps:
            gate = "Gate 1 (spec-only)" if r["modo"] == "spec-only" else "Gate 2"
            pre = "—" if r["modo"] == "spec-only" else ("PASS" if r["preflight"] else "**FAIL**")
            out.append(
                f"| `{r['feature']}` | `{r['version']}` | {gate} | {r['veredicto']} | {pre} | "
                f"{r['critical_count']} | {r['high_count']} | {r['medium_count']} | "
                f"{r['low_count']} |"
            )
        g1 = [r for r in reps if r["modo"] == "spec-only"]
        g2 = [r for r in reps if r["modo"] != "spec-only"]

        def bloq(rs: list[dict[str, Any]]) -> int:
            return sum(int(r["critical_count"]) + int(r["high_count"]) for r in rs)

        out += [
            "",
            f"- Gate 1: {len(g1)} ejecuciones (rondas × Features), {bloq(g1)} hallazgos "
            "bloqueantes (CRITICAL+HIGH) antes de escribir código.",
            f"- Gate 2: {len(g2)} intentos, {bloq(g2)} hallazgos bloqueantes; "
            f"{sum(1 for r in g2 if not r['preflight'])} rechazo(s) del pre-flight determinista.",
            "",
        ]
    out += [
        "## 5. Lo que no se puede medir con estas fuentes",
        "",
        "- **Costo por spec point**: no se registró el consumo de tokens/créditos por Feature.",
        "- **Human Intervention Ratio**: las decisiones pedidas a una persona no quedan en git "
        "(`human_interventions_count` se carga a mano).",
        "- **RDER** (defectos de requisito vs. de código en el showcase): no hubo showcase real.",
        "- **Tiempo activo (`activo≥`)**: es una **cota inferior** (commits separados por menos de "
        f"{UMBRAL_ACTIVO.total_seconds() / 3600:.0f} h cuentan como trabajo continuo). El tiempo "
        "total incluye días sin actividad; el trabajo previo al primer commit de cada tramo no "
        "queda registrado. El inicio de la spec es el primer commit en `SPECIFYING`.",
        "",
    ]
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gate", type=Path, help="carpeta con los validation-report.json")
    parser.add_argument("--write", action="store_true", help="escribe la telemetría en las metas")
    args = parser.parse_args()
    raiz = repo_root()
    commits = commits_del_repo()
    filas: list[dict[str, Any]] = []
    for spec in spec_dirs():
        meta_path = spec / "feature-meta.yaml"
        meta = load_yaml(meta_path)
        cs = ciclos(historial(meta_path))
        for i, c in enumerate(cs):
            ultimo = i == len(cs) - 1
            congelado, showcase = c.congelado, c.showcase
            spec_td = (congelado - c.inicio_spec) if congelado else None
            build_td = (c.showcase - c.congelado) if (c.showcase and c.congelado) else None
            filas.append(
                {
                    "feature": meta["feature_id"],
                    "version": c.version,
                    "estado": meta["lifecycle"]["status"],
                    "sp": meta["sizing"]["spec_points"] if ultimo else "—",
                    "sp_actual": meta["sizing"]["spec_points"],
                    "ultimo": ultimo,
                    "rondas_g1": len(c.versiones_spec) or 1,
                    "intentos_g2": c.intentos_g2,
                    "spec": spec_td,
                    "spec_activo": activo(c.inicio_spec, congelado, commits) if congelado else None,
                    "build": build_td,
                    "build_activo": activo(congelado, showcase, commits)
                    if congelado and showcase
                    else None,
                    "saltos": c.saltos,
                }
            )
            if args.write and ultimo and c.congelado:
                tel = meta.setdefault("telemetry", {})
                tel["started_building_at"] = c.congelado.isoformat()
                tel["completed_validation_at"] = c.showcase.isoformat() if c.showcase else None
                tel["cycle_time_hours"] = (
                    round(build_td.total_seconds() / 3600, 1) if build_td else None
                )
                write_yaml(meta_path, meta)
    destino = raiz / SALIDA
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(informe(filas, reportes(args.gate.resolve() if args.gate else None)))
    print(f"[metrics] {destino.relative_to(raiz)} ({len(filas)} ciclos)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
