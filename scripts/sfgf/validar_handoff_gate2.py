"""Valida el handoff a Gate 2 y las excepciones autorizadas de revisión interna.

Uso:
    uv run python -m scripts.sfgf.validar_handoff_gate2 --feature FEAT-000

Un veredicto interno `REVISE` bloquea por defecto. Solo puede iniciar Gate 2 si cada finding
abierto figura en `implementation-findings.yaml` y existe una excepción explícita, vigente y
firmada por una persona autorizada. La excepción permite evaluar, nunca declara aprobado Gate 2.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from .helpers import find_spec, load_yaml

_DISPOSICIONES = {"CORREGIDO", "ACEPTADO", "DIFERIDO", "DESCARTADO"}
_SEVERIDADES = {"CRITICAL", "HIGH", "MEDIUM", "LOW"}


class HandoffError(Exception):
    """El estado de revisión no permite iniciar Gate 2."""


def _texto(data: dict[str, Any], field: str) -> str:
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise HandoffError(f"falta `{field}` en el registro de findings")
    return value


def validar(feature: str) -> str:
    spec = find_spec(feature)
    if spec is None:
        raise HandoffError(f"no existe la spec de {feature}")
    review = load_yaml(spec / "internal-code-review.json")
    verdict = review.get("verdict")
    if verdict == "APPROVED":
        return "revisión interna APPROVED"
    if verdict != "REVISE":
        raise HandoffError("internal-code-review.json debe declarar APPROVED o REVISE")

    registro_path = spec / "implementation-findings.yaml"
    registro = load_yaml(registro_path)
    excepcion = registro.get("gate2_exception")
    if not isinstance(excepcion, dict) or excepcion.get("authorized") is not True:
        raise HandoffError("REVISE requiere gate2_exception.authorized: true en implementation-findings.yaml")
    for field in ("decision", "authorized_by", "authorized_at", "reason", "risk_acknowledgement"):
        _texto(excepcion, field)

    findings = registro.get("findings")
    if not isinstance(findings, list):
        raise HandoffError("implementation-findings.yaml debe contener la lista findings")
    registrados: dict[str, dict[str, Any]] = {}
    for finding in findings:
        if not isinstance(finding, dict):
            raise HandoffError("cada finding registrado debe ser un objeto")
        ident = _texto(finding, "id")
        if ident in registrados:
            raise HandoffError(f"el finding {ident} está duplicado")
        severity = _texto(finding, "severity")
        if severity not in _SEVERIDADES:
            raise HandoffError(f"{ident}: severidad inválida {severity}")
        disposition = _texto(finding, "disposition")
        if disposition not in _DISPOSICIONES:
            raise HandoffError(f"{ident}: disposición inválida {disposition}")
        for field in (
            "origin", "evidence", "affected_requirement", "decision", "authorized_by", "reason",
            "risk", "user_impact", "owner", "destination", "recorded_at", "closure_criterion",
        ):
            _texto(finding, field)
        if severity == "CRITICAL" and disposition != "CORREGIDO":
            raise HandoffError(f"{ident}: un CRITICAL no admite excepción para iniciar Gate 2")
        if severity == "HIGH" and disposition not in {"CORREGIDO", "ACEPTADO", "DIFERIDO"}:
            raise HandoffError(f"{ident}: HIGH requiere CORREGIDO, ACEPTADO o DIFERIDO")
        registrados[ident] = finding

    abiertos = review.get("findings")
    if not isinstance(abiertos, list) or not abiertos:
        raise HandoffError("REVISE debe contener findings para poder aplicar una excepción")
    faltantes = []
    for finding in abiertos:
        if not isinstance(finding, dict) or not isinstance(finding.get("id"), str):
            raise HandoffError("internal-code-review.json contiene un finding sin id")
        ident = finding["id"]
        entry = registrados.get(ident)
        if entry is None:
            faltantes.append(ident)
        elif entry["disposition"] == "CORREGIDO":
            raise HandoffError(f"{ident} sigue abierto en REVISE pero está marcado CORREGIDO")
    if faltantes:
        raise HandoffError("faltan findings abiertos en el registro: " + ", ".join(faltantes))
    return f"REVISE autorizado para Gate 2 ({len(abiertos)} findings registrados; no es aprobación)"


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--feature", required=True)
    args = parser.parse_args()
    try:
        detail = validar(args.feature)
    except HandoffError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"[handoff-gate2] {args.feature}: {detail}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
