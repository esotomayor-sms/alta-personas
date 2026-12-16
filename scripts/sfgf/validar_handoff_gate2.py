"""Valida el handoff a Gate 2 y las excepciones autorizadas de revisión interna.

Uso:
    uv run python -m scripts.sfgf.validar_handoff_gate2 --feature FEAT-000

Un veredicto interno `REVISE` bloquea por defecto. Solo puede iniciar Gate 2 si cada finding
abierto figura una única vez en `implementation-findings.yaml` y existe una excepción explícita,
vigente y firmada por una persona autorizada. La excepción permite evaluar, nunca declara aprobado
Gate 2.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from .helpers import find_spec, load_yaml

_DISPOSICIONES = {"CORREGIDO", "ACEPTADO", "DIFERIDO", "DESCARTADO"}
_SEVERIDADES = {"CRITICAL", "HIGH", "MEDIUM", "LOW"}
_ORIGENES = {"internal-review", "gate2"}
_CERRADOS = {"CLOSED", "CORREGIDO", "RESOLVED"}
_CAMPOS_FINDING = (
    "origin",
    "evidence",
    "affected_requirement",
    "decision",
    "authorized_by",
    "reason",
    "risk",
    "user_impact",
    "owner",
    "destination",
    "recorded_at",
    "closure_criterion",
)


class HandoffError(Exception):
    """El estado de revisión no permite iniciar Gate 2."""


def _texto(data: dict[str, Any], field: str) -> str:
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise HandoffError(f"falta `{field}` en el registro de findings")
    return value


def _cargar(path: Path, nombre: str) -> dict[str, Any]:
    try:
        return load_yaml(path)
    except OSError as exc:
        raise HandoffError(f"no se pudo leer {nombre}: {exc.strerror}") from exc


def _findings_por_estado(
    review: dict[str, Any],
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    findings = review.get("findings")
    if not isinstance(findings, list) or not findings:
        raise HandoffError("REVISE debe contener findings para poder aplicar una excepción")

    abiertos: dict[str, dict[str, Any]] = {}
    cerrados: dict[str, dict[str, Any]] = {}
    for finding in findings:
        if not isinstance(finding, dict):
            raise HandoffError("internal-code-review.json contiene un finding inválido")
        ident = _texto(finding, "id")
        if ident in abiertos or ident in cerrados:
            raise HandoffError(f"internal-code-review.json tiene el finding {ident} duplicado")
        severity = _texto(finding, "severity")
        if severity not in _SEVERIDADES:
            raise HandoffError(
                f"{ident}: severidad inválida en internal-code-review.json: {severity}"
            )
        estado = finding.get("status")
        if isinstance(estado, str) and estado.upper() in _CERRADOS:
            cerrados[ident] = finding
        else:
            abiertos[ident] = finding
    if not abiertos:
        raise HandoffError("REVISE no tiene findings abiertos para poder aplicar una excepción")
    return abiertos, cerrados


def _validar_registro(
    registro: dict[str, Any],
    feature: str,
    spec: Path,
    abiertos: dict[str, dict[str, Any]],
    cerrados: dict[str, dict[str, Any]],
) -> None:
    if registro.get("feature_id") != feature:
        raise HandoffError("implementation-findings.yaml tiene un feature_id distinto")
    excepcion = registro.get("gate2_exception")
    if not isinstance(excepcion, dict) or excepcion.get("authorized") is not True:
        raise HandoffError(
            "REVISE requiere gate2_exception.authorized: true en implementation-findings.yaml"
        )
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
        origin = _texto(finding, "origin")
        if origin not in _ORIGENES:
            raise HandoffError(f"{ident}: origen inválido {origin}")
        severity = _texto(finding, "severity")
        if severity not in _SEVERIDADES:
            raise HandoffError(f"{ident}: severidad inválida {severity}")
        disposition = _texto(finding, "disposition")
        if disposition not in _DISPOSICIONES:
            raise HandoffError(f"{ident}: disposición inválida {disposition}")
        for field in _CAMPOS_FINDING:
            _texto(finding, field)
        registrados[ident] = finding

    extra = sorted(
        ident
        for ident, finding in registrados.items()
        if finding["origin"] == "internal-review"
        and ident not in abiertos
        and ident not in cerrados
    )
    if extra:
        raise HandoffError(
            "sobran findings de revisión interna en el registro: " + ", ".join(extra)
        )

    evidence_base = f".kiro/specs/{spec.name}/internal-code-review.json#"
    for ident, review_finding in cerrados.items():
        entry = registrados.get(ident)
        if entry is None:
            continue
        if entry["origin"] != "internal-review":
            raise HandoffError(f"{ident}: el origen debe ser internal-review")
        if entry["severity"] != review_finding["severity"]:
            raise HandoffError(f"{ident}: la severidad no coincide con internal-code-review.json")
        if entry["evidence"] != evidence_base + ident:
            raise HandoffError(
                f"{ident}: la evidencia no referencia el finding de revisión interna"
            )
        if entry["disposition"] != "CORREGIDO":
            raise HandoffError(f"{ident} está cerrado pero no está marcado CORREGIDO")

    for ident, review_finding in abiertos.items():
        entry = registrados.get(ident)
        if entry is None:
            raise HandoffError(f"falta el finding abierto {ident} en el registro")
        if entry["origin"] != "internal-review":
            raise HandoffError(f"{ident}: el origen debe ser internal-review")
        if entry["severity"] != review_finding["severity"]:
            raise HandoffError(f"{ident}: la severidad no coincide con internal-code-review.json")
        if entry["evidence"] != evidence_base + ident:
            raise HandoffError(
                f"{ident}: la evidencia no referencia el finding de revisión interna"
            )
        if entry["disposition"] == "CORREGIDO":
            raise HandoffError(f"{ident} sigue abierto en REVISE pero está marcado CORREGIDO")
        if entry["severity"] == "CRITICAL":
            raise HandoffError(f"{ident}: un CRITICAL no admite excepción para iniciar Gate 2")
        if entry["severity"] == "HIGH" and entry["disposition"] not in {"ACEPTADO", "DIFERIDO"}:
            raise HandoffError(f"{ident}: HIGH requiere ACEPTADO o DIFERIDO para la excepción")


def validar(feature: str) -> str:
    spec = find_spec(feature)
    if spec is None:
        raise HandoffError(f"no existe la spec de {feature}")
    review = _cargar(spec / "internal-code-review.json", "internal-code-review.json")
    verdict = review.get("verdict")
    if verdict == "APPROVED":
        return "revisión interna APPROVED"
    if verdict != "REVISE":
        raise HandoffError("internal-code-review.json debe declarar APPROVED o REVISE")

    abiertos, cerrados = _findings_por_estado(review)
    _validar_registro(
        _cargar(spec / "implementation-findings.yaml", "implementation-findings.yaml"),
        feature,
        spec,
        abiertos,
        cerrados,
    )
    return "REVISE autorizado para Gate 2 (findings abiertos registrados; no es aprobación)"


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
