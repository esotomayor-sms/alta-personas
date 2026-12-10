"""Verifica que `requirements.md` no haya cambiado desde la aprobación (spec congelado).

Salida 0 = OK, 1 = el contrato cambió sin nueva versión o falta el hash con qué compararlo.
Usado en CI y por el workflow de construcción.

El contrato está congelado desde que se firma el Gate 1 (`SPEC_APPROVED`) hasta `RELEASED`: un
cambio en cualquiera de esos estados es un Change Request y debe pasar antes por `SPECIFYING`.
En `BLOCKED` (que puede venir de antes o de después del Gate 1) se compara solo si hay hash.
"""

from __future__ import annotations

import argparse
import hashlib
import sys

from .helpers import find_spec, load_yaml

_CONGELADOS = {
    "SPEC_APPROVED",
    "AGENT_BUILDING",
    "INDEPENDENT_VALIDATION",
    "CLIENT_SHOWCASE",
    "RELEASED",
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--feature", required=True)
    args = parser.parse_args()
    spec = find_spec(args.feature)
    if not spec:
        return 0
    meta = load_yaml(spec / "feature-meta.yaml")
    status = (meta.get("lifecycle") or {}).get("status")
    if status not in _CONGELADOS and status != "BLOCKED":
        return 0
    recorded = (meta.get("lifecycle") or {}).get("requirements_sha256")
    if not recorded:
        if status == "BLOCKED":
            return 0
        print(
            f"error: {args.feature} está en {status} sin requirements_sha256: no hay con qué "
            "comparar el contrato. Ejecutá record_freeze.",
            file=sys.stderr,
        )
        return 1
    actual = hashlib.sha256((spec / "requirements.md").read_bytes()).hexdigest()
    if recorded != actual:
        print(
            f"error: requirements.md de {args.feature} cambió durante {status} sin nueva versión.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
