"""Genera las planillas de aceptación del Gate 3 (`docs/showcase/UAT-FEAT-XXX.md`).

Una fila por cláusula EARS de `requirements.md`: dónde se ve en el guion del showcase
(`scripts/showcase/guion.py`), qué dejó el Gate 2 ya registrado e inmutable, y una casilla de
aceptación. Las cláusulas que no se pueden mostrar en una demo (concurrencia, logs, límites
 técnicos) se aceptan sobre la evidencia del Gate 2.

    uv run python -m scripts.showcase.planilla [--check]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from scripts.sfgf.gate2_registro import RegistroError, validar_reporte_gate2_aprobado
from scripts.sfgf.helpers import load_yaml, repo_root, spec_dirs
from scripts.showcase.guion import PASOS

_CLAUSULA = re.compile(r"^- \*\*`(REQ-[A-Z0-9.-]+)` \(([^)]*)\)\*\*: (.*)$")
SALIDA = Path("docs/showcase")


def clausulas(requirements: str) -> list[tuple[str, str, str]]:
    return [m.groups() for linea in requirements.splitlines() if (m := _CLAUSULA.match(linea))]  # type: ignore[misc]


def pasos_por_clausula() -> dict[str, list[int]]:
    mapa: dict[str, list[int]] = {}
    for n, paso in enumerate(PASOS, 1):
        for c in paso.clausulas:
            mapa.setdefault(c, []).append(n)
    return mapa


def _celda(texto: str) -> str:
    return texto.replace("|", "\\|")


def planilla(spec: Path, mapa: dict[str, list[int]]) -> tuple[str, str]:
    meta = load_yaml(spec / "feature-meta.yaml")
    fid, lc = meta["feature_id"], meta["lifecycle"]
    g2 = lc["gate_2_antigravity_validation"]
    reporte = validar_reporte_gate2_aprobado(spec, lc, fid)
    funcional = reporte.parent / "functional.json"
    trazas: dict[str, dict] = {}
    if funcional.is_file():
        trazas = {
            t["req_id"]: t for t in json.loads(funcional.read_text())["requirements_traceability"]
        }
    filas, en_demo = [], 0
    for req, patron, texto in clausulas((spec / "requirements.md").read_text()):
        pasos = mapa.get(f"{fid}:{req}", [])
        en_demo += bool(pasos)
        donde = ", ".join(f"Paso {n}" for n in pasos) if pasos else "Evidencia técnica (Gate 2)"
        traza = trazas.get(req)
        g2_txt = f"{traza['status']} · {len(traza.get('test_refs', []))} tests" if traza else "—"
        filas.append(f"| `{req}` | {patron} | {_celda(texto)} | {donde} | {g2_txt} | ☐ Sí ☐ No | |")
    total = len(filas)
    commit = str(g2["last_evaluated_commit"])[:7]
    gate_2 = f"{g2['verdict']} en el intento {g2['attempts']} · commit {commit}"
    cobertura = f"{total} ({en_demo} se ven en el guion; {total - en_demo} se aceptan sobre Gate 2)"
    md = (
        f"""# Planilla de aceptación (Gate 3) — `{fid}`: {meta["title"]}

> Generada por `scripts/showcase/planilla.py`. No editar a mano: se regenera desde el contrato.

| Dato | Valor |
| :--- | :--- |
| Versión del contrato | `{lc["spec_version"]}` |
| Hash congelado de `requirements.md` | `{lc["requirements_sha256"][:16]}…` |
| Gate 2 | `{gate_2}` |
| Cláusulas | {cobertura} |
| Estado actual | `{lc["status"]}` |

## Cómo se usa
1. Se corre el guion con `uv run python -m scripts.showcase.guion --pausa`. Entre pasos,
   el operador confirma con Enter. Para automatización sin pausas se usa `--no-interactivo`.
2. En cada paso, quienes aceptan por **Cliente — IT** y **Cliente — RRHH** marcan **Sí** en las
   cláusulas que el paso demuestra.
3. Las cláusulas marcadas "Evidencia técnica (Gate 2)" se revisan sobre el reporte del Gate 2
   (`validation-report.md`): son comportamientos que una demo no puede mostrar (concurrencia,
   logs, límites de tamaño, orden de validaciones).
4. Una cláusula marcada **No** se anota en *Observaciones* y va a triage: si el sistema no hace
   lo que la cláusula dice, es un **bug** (se corrige sin cambiar el contrato); si la cláusula no
   dice lo que el negocio necesita, es un **Change Request** (nueva versión del contrato).

## Cláusulas
| ID | Patrón | Cláusula | Dónde se ve | Gate 2 | Acepta | Observaciones |
| :---: | :---: | :--- | :--- | :---: | :---: | :--- |
"""
        + "\n".join(filas)
        + """

## Recibo de aprobación
La evidencia de las firmas de **Cliente — IT**, **Cliente — RRHH** y **Spec Architect** queda en
un recibo UAT inmutable y con acceso controlado, fuera de este repositorio. No se escriben nombres
ni firmas en esta planilla ni en `feature-meta.yaml`. Al registrar el resultado se conserva solo la
referencia opaca y el SHA-256 del recibo.

> Con una aceptación registrada, la Feature puede pasar de `CLIENT_SHOWCASE` a `RELEASED` (merge y
tag de versión).
"""
    )
    return fid, md


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check", action="store_true", help="falla si las planillas están desactualizadas"
    )
    args = parser.parse_args()
    raiz = repo_root()
    salida = raiz / SALIDA
    mapa = pasos_por_clausula()
    generadas: list[tuple[str, str]] = []
    for spec in spec_dirs():
        meta = load_yaml(spec / "feature-meta.yaml")
        if meta["lifecycle"]["status"] not in ("CLIENT_SHOWCASE", "RELEASED"):
            continue
        try:
            generadas.append(planilla(spec, mapa))
        except RegistroError as exc:
            print(
                f"error: {meta['feature_id']} no tiene evidencia Gate 2 registrada y APPROVED: {exc}",
                file=sys.stderr,
            )
            return 1
    conocidas = {
        c
        for spec in spec_dirs()
        for c in (
            f"{load_yaml(spec / 'feature-meta.yaml')['feature_id']}:{r}"
            for r, _, _ in clausulas((spec / "requirements.md").read_text())
        )
    }
    huerfanas = sorted(set(mapa) - conocidas)
    if huerfanas:
        print(
            f"error: el guion cita cláusulas que no existen: {', '.join(huerfanas)}",
            file=sys.stderr,
        )
        return 1
    desactualizadas = []
    for fid, md in generadas:
        destino = salida / f"UAT-{fid}.md"
        if args.check:
            if not destino.is_file() or destino.read_text() != md:
                desactualizadas.append(destino.name)
        else:
            salida.mkdir(parents=True, exist_ok=True)
            destino.write_text(md)
            print(f"[uat] {destino.relative_to(raiz)}")
    if desactualizadas:
        print(f"error: planillas desactualizadas: {', '.join(desactualizadas)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
