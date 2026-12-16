"""Informe del Gate 1: lo que necesita quien firma, en una página.

Uso:
    python -m scripts.sfgf.gate1_report --feature FEAT-002 [--base origin/main]
    python -m scripts.sfgf.gate1_report --head-ref "$HEAD_REF" [--base origin/main]

Imprime markdown con el estado, la versión, el resultado de `lint_spec`, el estado del análisis de
requisitos (al día, ausente, de otra versión o con hallazgos abiertos), las firmas y, con `--base`,
las cláusulas nuevas, modificadas y quitadas respecto de esa referencia. No modifica nada.

Con `--head-ref` solo actúa si la rama es de especificación (`spec/FEAT-NNN-...`); en cualquier otra
no imprime nada: el CI lo puede llamar siempre y volcar la salida en el resumen del job.
Salida: 0 = informe impreso (o rama ajena), 2 = error de uso.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

from .auditoria_spec import ARCHIVO as ARCHIVO_AUDITORIA
from .auditoria_spec import campo, estado_auditoria
from .contrato import Contrato, cargar, sin_formato
from .helpers import find_spec, load_yaml, repo_root
from .lint_spec import revisar
from .rondas_auditoria_spec import ARCHIVO as ARCHIVO_RONDAS
from .rondas_auditoria_spec import RondasError, recomendacion, resumen
from .rondas_auditoria_spec import cargar as cargar_rondas
from .sign_gate1 import _estado_analisis

_RAMA_SPEC = re.compile(r"^spec/(FEAT-\d{3})(?:-|$)")
_VERSION = re.compile(r"\*\*Versi[oó]n\*\*:\s*`(\d+\.\d+\.\d+)`")


def _contenido_en_base(base: str, ruta: Path) -> str | None:
    """El archivo tal como estaba en `base`, o `None` si no existía (o la referencia no existe)."""
    relativa = ruta.relative_to(repo_root()).as_posix()
    proc = subprocess.run(
        ["git", "show", f"{base}:{relativa}"],
        cwd=repo_root(),
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.stdout if proc.returncode == 0 else None


def _por_id(texto: str) -> dict[str, str]:
    return {c.id: sin_formato(c.linea) for c in Contrato(requirements=texto).clausulas()}


def _cambios(base: str, spec: Path) -> list[str]:
    anterior = _contenido_en_base(base, spec / "requirements.md")
    if anterior is None:
        return [f"- Cambios contra `{base}`: **Feature nueva** (no existe en esa referencia)."]
    antes = _por_id(anterior)
    ahora = _por_id((spec / "requirements.md").read_text(encoding="utf-8"))
    nuevas = sorted(set(ahora) - set(antes))
    quitadas = sorted(set(antes) - set(ahora))
    modificadas = sorted(i for i in set(ahora) & set(antes) if ahora[i] != antes[i])
    if not (nuevas or quitadas or modificadas):
        return [f"- Cambios contra `{base}`: sin cambios en las cláusulas."]
    lineas = [f"- Cambios contra `{base}`:"]
    for titulo, ids in (("nuevas", nuevas), ("modificadas", modificadas), ("quitadas", quitadas)):
        if ids:
            lineas.append(
                f"  - {titulo.capitalize()} ({len(ids)}): " + ", ".join(f"`{i}`" for i in ids)
            )
    return lineas


def _firma(signoff: dict[str, object], rol: str) -> str:
    prefijo = "client" if rol == "cliente" else "architect"
    if not signoff.get(f"{prefijo}_approved"):
        return f"{rol}: pendiente"
    texto = f"{rol}: {signoff.get(f'{prefijo}_approver')} ({signoff.get(f'{prefijo}_approved_at')})"
    if rol == "cliente" and signoff.get("client_delegated_by"):
        texto += (
            f", firma delegada por {signoff.get('client_delegated_by')}, "
            f"evidencia: {signoff.get('client_evidence')}"
        )
    return texto


def _modo(signoff: dict[str, object]) -> str | None:
    modo = signoff.get("mode")
    return f"- Modo de firma: `{modo}`" if modo else None


def _linea_auditoria(spec: Path) -> str:
    """Estado de la auditoría spec-only, con quién la hizo y qué garantías tiene."""
    ok, motivo = estado_auditoria(spec)
    if not (spec / ARCHIVO_AUDITORIA).is_file():
        return "- Auditoría spec-only (opcional): no se registró."
    if not ok:
        return f"- Auditoría spec-only (opcional): **no está en verde** (no bloquea): {motivo}."
    texto = (spec / ARCHIVO_AUDITORIA).read_text(encoding="utf-8", errors="replace")
    ejecutor = campo(texto, "Ejecutor")
    quien = campo(texto, "Modelo") or campo(texto, "Motor")
    return (
        f"- Auditoría spec-only (opcional): al día (ejecutor `{ejecutor}`, `{quien}`, familia "
        f"`{campo(texto, 'Familia del auditor')}`). Garantías: {campo(texto, 'Garantías')}."
    )


def _linea_rondas(spec: Path) -> str | None:
    """Rondas de la auditoría y qué recomienda el registro; nada si no se llevan rondas."""
    try:
        registro = cargar_rondas(spec)
    except RondasError as exc:
        return f"- Rondas de auditoría: **{ARCHIVO_RONDAS} ilegible**: {exc}"
    if registro is None:
        return None
    return f"- Rondas de auditoría: {resumen(registro)}. {recomendacion(registro)}"


def informe(spec: Path, base: str | None) -> str:
    meta = load_yaml(spec / "feature-meta.yaml")
    lifecycle = meta.get("lifecycle") or {}
    contrato = cargar(spec)
    errores = revisar(contrato, repo_root())
    texto = contrato.requirements
    version = _VERSION.search(texto)
    ok, motivo = _estado_analisis(spec)
    signoff = lifecycle.get("gate_1_spec_signoff") or {}
    lineas = [
        f"## Gate 1 — {meta.get('feature_id')} · {meta.get('slug')}",
        f"- Estado: `{lifecycle.get('status')}` · Versión declarada: "
        f"`{version.group(1) if version else 'sin declarar'}` · `spec_version` del meta: "
        f"`{lifecycle.get('spec_version')}` · Talla: {meta.get('sizing', {}).get('t_shirt')}",
        f"- Contrato: {len(contrato.clausulas())} cláusulas y {len(contrato.propiedades())} "
        "propiedades.",
    ]
    if errores:
        lineas.append(f"- `lint_spec`: **{len(errores)} error(es)**")
        lineas.extend(f"  - {e}" for e in errores)
    else:
        lineas.append("- `lint_spec`: sin errores.")
    lineas.append(
        "- Análisis de requisitos: " + ("al día." if ok else f"**no habilita**: {motivo}.")
    )
    lineas.append(_linea_auditoria(spec))
    if (linea_rondas := _linea_rondas(spec)) is not None:
        lineas.append(linea_rondas)
    lineas.append(f"- Firmas: {_firma(signoff, 'cliente')} · {_firma(signoff, 'arquitecto')}")
    if modo := _modo(signoff):
        lineas.append(modo)
    if base:
        lineas.extend(_cambios(base, spec))
    return "\n".join(lineas) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    origen = parser.add_mutually_exclusive_group(required=True)
    origen.add_argument("--feature")
    origen.add_argument("--head-ref", help="rama del PR; solo actúa si es spec/FEAT-NNN-...")
    parser.add_argument("--base", help="referencia contra la cual comparar las cláusulas")
    args = parser.parse_args()
    feature = args.feature
    if args.head_ref is not None:
        coincidencia = _RAMA_SPEC.match(args.head_ref)
        if coincidencia is None:
            return 0
        feature = coincidencia.group(1)
    spec = find_spec(feature)
    if spec is None:
        print(f"error: no existe la spec de {feature}", file=sys.stderr)
        return 2
    print(informe(spec, args.base), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
