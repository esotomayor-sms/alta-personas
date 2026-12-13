"""Registra el resultado real de la sesión de showcase en `feature-meta.yaml`.

Solo actualiza `lifecycle.gate_3_client_uat`. El Gate 1 ya ocurrió antes de construir: sus firmas,
fechas, modo, delegación y evidencia son inmutables para este registrar.
No cambia el estado: el paso a `RELEASED` se hace después del merge con `set_status`.

    uv run python -m scripts.showcase.registrar_aceptacion --feature FEAT-001 \\
        --cliente "Nombre Apellido (IT)" --cliente "Nombre Apellido (RRHH)" \\
        --arquitecto "Nombre Apellido (Spec Architect)" [--rechazada]
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime

from scripts.sfgf.helpers import find_spec, load_yaml, write_yaml


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--feature", required=True)
    parser.add_argument(
        "--cliente", action="append", required=True, help="quien acepta por el cliente"
    )
    parser.add_argument("--arquitecto", required=True, help="quien registra la sesión UAT")
    parser.add_argument("--rechazada", action="store_true", help="la sesión no aceptó la Feature")
    args = parser.parse_args()
    spec = find_spec(args.feature)
    if spec is None:
        print(f"error: no existe la spec de {args.feature}", file=sys.stderr)
        return 2
    nombres = [*args.cliente, args.arquitecto]
    if any(not n.strip() or "simulado" in n.lower() for n in nombres):
        print("error: hacen falta nombres reales", file=sys.stderr)
        return 1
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
    clientes = " · ".join(n.strip() for n in args.cliente)
    lc["gate_3_client_uat"].update(
        accepted=not args.rechazada,
        accepted_by=clientes,
        accepted_at=ahora,
    )
    write_yaml(meta_path, meta)
    resultado = "RECHAZADA (va a triage)" if args.rechazada else "aceptada"
    print(f"[uat] {args.feature} {resultado} por {clientes}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
