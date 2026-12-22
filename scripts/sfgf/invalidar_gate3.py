"""Invalida el Gate 3 registrado de una Feature y lo pasa al historial con el motivo.

Para corregir una aceptación que no vale (por ejemplo, un recibo que completó un agente o una
sesión que no ocurrió) sin editar `feature-meta.yaml` a mano. El registro original no se borra:
queda en `gate_3_client_uat_history` con `invalidated_at` y `invalidated_reason`.

    uv run python -m scripts.sfgf.set_status --feature FEAT-XXX --to BLOCKED
    uv run python -m scripts.sfgf.invalidar_gate3 --feature FEAT-XXX --motivo "<por qué no vale>"
    uv run python -m scripts.sfgf.set_status --feature FEAT-XXX --to CLIENT_SHOWCASE

Después: una sesión UAT nueva con `preview --gate3` y `registrar_aceptacion`. Exige la Feature en
`BLOCKED`: invalidar es una decisión humana sobre una Feature detenida, no un paso del flujo normal.
Salida: 0 = invalidado, 1 = no corresponde, 2 = error de uso.
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime

from .helpers import find_spec, load_yaml, write_yaml

_VACIO = {
    "accepted": False,
    "accepted_at": None,
    "receipt_ref": "",
    "receipt_sha256": "",
    "merged_pr_url": "",
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--feature", required=True)
    parser.add_argument("--motivo", required=True, help="por qué la aceptación registrada no vale")
    args = parser.parse_args(argv)
    motivo = args.motivo.strip()
    if len(motivo) < 15:
        print("error: el motivo tiene que explicar por qué no vale (15 caracteres o más)",
              file=sys.stderr)  # fmt: skip
        return 2
    spec = find_spec(args.feature)
    if spec is None:
        print(f"error: no existe la spec de {args.feature}", file=sys.stderr)
        return 2
    ruta = spec / "feature-meta.yaml"
    meta = load_yaml(ruta)
    lifecycle = meta.setdefault("lifecycle", {})
    if lifecycle.get("status") != "BLOCKED":
        print(
            f"error: {args.feature} está en {lifecycle.get('status')}: primero "
            f"`set_status --feature {args.feature} --to BLOCKED`",
            file=sys.stderr,
        )
        return 1
    uat = lifecycle.get("gate_3_client_uat") or {}
    if not (uat.get("receipt_ref") or uat.get("accepted_at")):
        print(f"error: {args.feature} no tiene un Gate 3 registrado", file=sys.stderr)
        return 1
    telemetria = meta.setdefault("telemetry", {})
    ahora = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    lifecycle.setdefault("gate_3_client_uat_history", []).append(
        {
            **uat,
            "released_at": telemetria.get("released_at"),
            "invalidated_at": ahora,
            "invalidated_reason": motivo,
        }
    )
    lifecycle["gate_3_client_uat"] = dict(_VACIO)
    telemetria["released_at"] = None
    write_yaml(ruta, meta)
    print(
        f"[gate3] {args.feature}: aceptación {uat.get('receipt_ref') or '(sin referencia)'} "
        "invalidada y archivada en gate_3_client_uat_history"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
