"""Valida todos los feature-meta.yaml (estados, gates, tallas, dependencias).

Salida 0 = OK. Usado en CI (governance) y en el Gate 1.
"""

from __future__ import annotations

import sys
from typing import Any

from .gate2_registro import RegistroError, validar_reporte_gate2_aprobado
from .helpers import load_yaml, spec_dirs

ALLOWED_STATUS = {
    "DISCOVERY",
    "SPECIFYING",
    "SPEC_APPROVED",
    "AGENT_BUILDING",
    "INDEPENDENT_VALIDATION",
    "CLIENT_SHOWCASE",
    "RELEASED",
    "BLOCKED",
}
POINTS = {"XS": 1, "S": 2, "M": 4, "L": 8}
_PAST_GATE1 = {
    "SPEC_APPROVED",
    "AGENT_BUILDING",
    "INDEPENDENT_VALIDATION",
    "CLIENT_SHOWCASE",
    "RELEASED",
}


def release_errors(fid: str, lifecycle: dict[str, Any]) -> list[str]:
    """`RELEASED` exige Gate 2 registrado, Gate 3 aceptado y recibo no sensible."""
    errores = []
    if (lifecycle.get("gate_2_antigravity_validation") or {}).get("verdict") != "APPROVED":
        errores.append(f"{fid}: RELEASED sin Gate 2 APPROVED")
    uat = lifecycle.get("gate_3_client_uat") or {}
    if not (
        uat.get("accepted")
        and uat.get("accepted_at")
        and uat.get("receipt_ref")
        and uat.get("receipt_sha256")
    ):
        errores.append(
            f"{fid}: RELEASED sin aceptación Gate 3 con recibo "
            "(accepted, accepted_at, receipt_ref, receipt_sha256)"
        )
    signoff = lifecycle.get("gate_1_spec_signoff") or {}
    firmas = [
        signoff.get("client_approver") or "",
        signoff.get("architect_approver") or "",
    ]
    if any("simulado" in f.lower() for f in firmas):
        errores.append(f"{fid}: RELEASED con firmas simuladas: hacen falta las firmas reales")
    errores += _errores_del_modo_gate3(fid, uat)
    errores += _errores_de_la_version_mostrada(fid, lifecycle, uat)
    return errores


def _errores_de_la_version_mostrada(
    fid: str, lifecycle: dict[str, Any], uat: dict[str, Any]
) -> list[str]:
    """Con el esquema 2 del Gate 3, lo mostrado tiene que ser lo evaluado por el Gate 2.

    Un registro anterior (sin `uat_schema`) se lee con la regla vigente cuando se registró, también
    en `RELEASED`: recopiar el tooling no puede dejar en rojo el `main` de un producto liberado.
    """
    if uat.get("uat_schema") != 2:
        return []
    evaluado = (lifecycle.get("gate_2_antigravity_validation") or {}).get("last_evaluated_commit")
    if not uat.get("previewed_head") or uat.get("previewed_sha") != evaluado:
        return [
            f"{fid}: el Gate 3 no registra como versión mostrada el commit evaluado por el Gate 2"
        ]
    return []


def _errores_del_modo_gate3(fid: str, uat: dict[str, Any]) -> list[str]:
    """El Gate 3 declara cómo se firmó (`registrar_aceptacion`) y lo simulado no se libera.

    Un registro sin `mode` es anterior a este control y se lee como `estricto`.
    """
    modo = uat.get("mode") or "estricto"
    if modo not in {"estricto", "delegado"}:
        return [f"{fid}: modo de firma del Gate 3 desconocido: {modo!r}"]
    errores = []
    roles = uat.get("delegated_roles") or []
    evidencia = str(uat.get("delegation_evidence") or "").strip()
    if modo == "delegado" and not (roles and evidencia):
        errores.append(
            f"{fid}: Gate 3 delegado sin los roles delegados o sin la evidencia de la delegación"
        )
    if uat.get("completed_by") == "agente":
        errores.append(
            f"{fid}: RELEASED con un Gate 3 que completó un agente: la aceptación la completan "
            "y firman personas"
        )
    textos = [str(uat.get("receipt_ref") or ""), evidencia, *(str(r) for r in roles)]
    if uat.get("simulated") is True or any("simulad" in t.lower() for t in textos):
        errores.append(
            f"{fid}: RELEASED con un Gate 3 simulado: hace falta la aceptación real o delegada"
        )
    return errores


def main() -> int:
    errors: list[str] = []
    by_id: dict[str, dict[str, Any]] = {}
    for spec in spec_dirs():
        meta = load_yaml(spec / "feature-meta.yaml")
        fid = meta.get("feature_id")
        if not fid:
            errors.append(f"{spec.name}: falta feature_id")
            continue
        by_id[fid] = meta
        lifecycle = meta.get("lifecycle") or {}
        status = lifecycle.get("status")
        if status not in ALLOWED_STATUS:
            errors.append(f"{fid}: estado inválido {status}")
        sizing = meta.get("sizing") or {}
        tshirt = sizing.get("t_shirt")
        if tshirt not in POINTS:
            errors.append(f"{fid}: talla inválida {tshirt}")
        elif sizing.get("spec_points") != POINTS[tshirt]:
            errors.append(f"{fid}: spec_points no coincide con la talla {tshirt}")
        if status in _PAST_GATE1:
            signoff = lifecycle.get("gate_1_spec_signoff") or {}
            if not (signoff.get("client_approved") and signoff.get("architect_approved")):
                errors.append(f"{fid}: en {status} sin sign-off del Gate 1 completo")
            if not lifecycle.get("requirements_sha256"):
                errors.append(f"{fid}: en {status} sin requirements_sha256")
        if status in {"CLIENT_SHOWCASE", "RELEASED"}:
            try:
                # En CLIENT_SHOWCASE el código tiene que seguir siendo el evaluado; una Feature
                # RELEASED ya está en main, que sigue cambiando: ahí se verifica la evidencia.
                validar_reporte_gate2_aprobado(
                    spec, lifecycle, str(fid), exigir_codigo=status == "CLIENT_SHOWCASE"
                )
            except RegistroError as exc:
                errors.append(f"{fid}: {status} sin reporte Gate 2 registrado y APPROVED ({exc})")
        if status == "RELEASED":
            errors.extend(release_errors(fid, lifecycle))
    for fid, meta in by_id.items():
        for dep in meta.get("dependencies") or []:
            dep_meta = by_id.get(dep)
            if dep_meta is None:
                errors.append(f"{fid}: dependencia desconocida {dep}")
            else:
                dep_wave = dep_meta.get("product_wave") or 0
                if dep_wave >= (meta.get("product_wave") or 0):
                    errors.append(f"{fid}: dependencia {dep} está en la misma wave o posterior")
    if errors:
        sys.stderr.write("Errores en feature-meta:\n- " + "\n- ".join(errors) + "\n")
        return 1
    print(f"[metas] {len(by_id)} Features válidas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
