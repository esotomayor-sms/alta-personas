"""Registra el resultado real de la sesión de showcase en `feature-meta.yaml`.

Solo actualiza `lifecycle.gate_3_client_uat`. El Gate 1 ya ocurrió antes de construir: sus firmas,
fechas, modo, delegación y evidencia son inmutables para este registrar.
No cambia el estado: el paso a `RELEASED` se hace después del merge con `set_status`.

    uv run python -m scripts.showcase.registrar_aceptacion --feature FEAT-001 \
        --cliente-it "Nombre Apellido" --cliente-rrhh "Nombre Apellido" \
        --arquitecto "Nombre Apellido (Spec Architect)" [--rechazada]
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime

from scripts.sfgf.helpers import find_spec, load_yaml, write_yaml


def _cliente(parser: argparse.ArgumentParser, option: str, help_text: str) -> None:
    parser.add_argument(option, action="append", default=[], help=help_text)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--feature", required=True)
    _cliente(parser, "--cliente-it", "quien acepta por Cliente — IT")
    _cliente(parser, "--cliente-rrhh", "quien acepta por Cliente — RRHH")
    parser.add_argument("--arquitecto", required=True, help="quien registra la sesión UAT")
    parser.add_argument("--rechazada", action="store_true", help="la sesión no aceptó la Feature")
    args = parser.parse_args()
    if len(args.cliente_it) != 1 or len(args.cliente_rrhh) != 1:
        print(
            "error: se requiere exactamente una aprobación de Cliente — IT y una de Cliente — RRHH",
            file=sys.stderr,
        )
        return 1
    clientes = [args.cliente_it[0], args.cliente_rrhh[0]]
    nombres = [*clientes, args.arquitecto]
    if any(not n.strip() or "simulado" in n.lower() for n in nombres):
        print("error: hacen falta nombres reales", file=sys.stderr)
        return 1
    spec = find_spec(args.feature)
    if spec is None:
        print(f"error: no existe la spec de {args.feature}", file=sys.stderr)
        return 2
    meta_path = spec / "feature-meta.yaml"
    meta = load_yaml(meta_path)
    lc = meta["lifecycle"]
    if lc.get("status") != "CLIENT_SHOWCASE":
        print(
            f"error: {args.feature} está en {lc.get('status')}, no en CLIENT_SHOWCASE",
            file=sys.stderr,
        )
        return 1
    ahora = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    aceptado_por = " · ".join(n.strip() for n in clientes)
    lc["gate_3_client_uat"].update(
        accepted=not args.rechazada,
        accepted_by=aceptado_por,
        accepted_at=ahora,
    )
    write_yaml(meta_path, meta)
    resultado = "RECHAZADA (va a triage)" if args.rechazada else "aceptada"
    print(f"[uat] {args.feature} {resultado} por {aceptado_por}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
