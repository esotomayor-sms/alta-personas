"""Transición determinista del estado de una Feature (validando precondiciones).

Uso: python -m scripts.sfgf.set_status --feature FEAT-002 --to SPEC_APPROVED
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import UTC, datetime

from .gate2_registro import RegistroError, validar_reporte_gate2_aprobado
from .helpers import find_spec, load_yaml, write_yaml
from .validar_handoff_gate2 import HandoffError
from .validar_handoff_gate2 import validar as validar_handoff_gate2
from .validate_metas import release_errors

_PAST_GATE1 = {
    "SPEC_APPROVED",
    "AGENT_BUILDING",
    "INDEPENDENT_VALIDATION",
    "CLIENT_SHOWCASE",
    "RELEASED",
}
# Máquina de estados de 04-gestion-de-proyectos-feature-driven.md §3. Saltearse un estado deja la
# telemetría sin la transición (por ejemplo, SPEC_APPROVED → INDEPENDENT_VALIDATION).
_PR = re.compile(r"https://github\.com/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+/pull/[0-9]+")
_TRANSICIONES = {
    "DISCOVERY": {"SPECIFYING"},
    "SPECIFYING": {"SPEC_APPROVED"},
    "SPEC_APPROVED": {"AGENT_BUILDING"},
    "AGENT_BUILDING": {"INDEPENDENT_VALIDATION"},
    "INDEPENDENT_VALIDATION": {"AGENT_BUILDING", "CLIENT_SHOWCASE"},  # rechazo → remediación
    "CLIENT_SHOWCASE": {"AGENT_BUILDING", "RELEASED", "SPECIFYING"},
    "RELEASED": {"SPECIFYING"},  # nueva versión de una Feature liberada
}


def _volver_a_build_por_uat_rechazada(lifecycle: dict[str, object]) -> str | None:
    """Conserva el recibo UAT rechazado e invalida la aprobación Gate 2 anterior."""
    uat = lifecycle.get("gate_3_client_uat")
    if not isinstance(uat, dict) or uat.get("accepted") is not False:
        return "AGENT_BUILDING desde CLIENT_SHOWCASE exige un recibo UAT rechazado"
    requeridos = ("accepted_at", "receipt_ref", "receipt_sha256")
    if not all(uat.get(campo) for campo in requeridos):
        return "el recibo UAT rechazado está incompleto"
    historial = lifecycle.setdefault("gate_3_client_uat_history", [])
    if not isinstance(historial, list):
        return "el historial de recibos UAT es inválido"
    historial.append(dict(uat))
    uat.clear()
    uat.update(accepted=False, accepted_at=None, receipt_ref="", receipt_sha256="")
    gate2 = lifecycle.get("gate_2_antigravity_validation")
    if not isinstance(gate2, dict) or gate2.get("verdict") != "APPROVED":
        return "el retorno por UAT rechazado exige un Gate 2 APPROVED previo"
    gate2.update(
        verdict="PENDING",
        last_evaluated_commit="",
        last_report_path="",
        gatekeeper_version="",
    )
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--feature", required=True)
    parser.add_argument("--to", required=True)
    parser.add_argument(
        "--pr",
        default="",
        help="con --to RELEASED: URL del PR de la Feature cuyo merge a main es el release",
    )
    args = parser.parse_args()
    spec = find_spec(args.feature)
    if not spec:
        print(f"error: no existe la spec de {args.feature}", file=sys.stderr)
        return 2
    meta_path = spec / "feature-meta.yaml"
    meta = load_yaml(meta_path)
    lifecycle = meta.setdefault("lifecycle", {})
    actual = lifecycle.get("status")
    permitidos = _TRANSICIONES.get(actual, set()) | {"BLOCKED"}
    if actual == "BLOCKED":
        permitidos = set(_TRANSICIONES) - {"RELEASED"}
    if args.to != actual and args.to not in permitidos:
        print(
            f"error: transición no permitida {actual} → {args.to} "
            f"(permitidas: {', '.join(sorted(permitidos))})",
            file=sys.stderr,
        )
        return 1
    if actual == "CLIENT_SHOWCASE" and args.to == "AGENT_BUILDING":
        if error := _volver_a_build_por_uat_rechazada(lifecycle):
            print(f"error: {error}", file=sys.stderr)
            return 1
    if actual == "AGENT_BUILDING" and args.to == "INDEPENDENT_VALIDATION":
        try:
            validar_handoff_gate2(args.feature)
        except HandoffError as exc:
            print(f"error: handoff a Gate 2 inválido: {exc}", file=sys.stderr)
            return 1
    if args.to in _PAST_GATE1:
        signoff = lifecycle.get("gate_1_spec_signoff") or {}
        if not (signoff.get("client_approved") and signoff.get("architect_approved")):
            print(f"error: {args.to} requiere el sign-off completo del Gate 1", file=sys.stderr)
            return 1
        if not lifecycle.get("requirements_sha256"):
            print("error: falta el requirements_sha256 (ejecutá record_freeze.py)", file=sys.stderr)
            return 1
    if args.to in {"CLIENT_SHOWCASE", "RELEASED"}:
        try:
            validar_reporte_gate2_aprobado(spec, lifecycle, args.feature)
        except RegistroError as exc:
            print(f"error: {args.to} requiere Gate 2 registrado y APPROVED: {exc}", file=sys.stderr)
            return 1
    if args.to == "RELEASED" and (errores := release_errors(args.feature, lifecycle)):
        print("error: " + "; ".join(errores), file=sys.stderr)
        return 1
    if args.to == "RELEASED" and not _PR.fullmatch(args.pr):
        print(
            "error: RELEASED exige --pr con la URL del PR de la Feature "
            "(https://github.com/<org>/<repo>/pull/<n>): su merge es el release",
            file=sys.stderr,
        )
        return 1
    if args.to == "RELEASED":
        lifecycle.setdefault("gate_3_client_uat", {})["merged_pr_url"] = args.pr
        meta.setdefault("telemetry", {})["released_at"] = datetime.now(UTC).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
    lifecycle["status"] = args.to
    write_yaml(meta_path, meta)
    print(f"[status] {args.feature} → {args.to}")
    if args.to == "SPEC_APPROVED" and actual != "SPEC_APPROVED":
        print(
            f"Siguiente paso: crear el worktree con "
            f"`uv run python -m scripts.sfgf.create_worktree --feature {args.feature}` y abrir "
            "Kiro sobre esa carpeta (el workflow no lo crea: solo lo verifica)."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
