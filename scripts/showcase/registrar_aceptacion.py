"""Registra el resultado real de una sesión UAT en `feature-meta.yaml`.

La evidencia de las firmas vive fuera del repositorio en un recibo inmutable con acceso
controlado. Este comando conserva únicamente su identificador opaco y su digest SHA-256; nunca
acepta, escribe ni muestra las identidades de quienes firmaron. El recibo debe incluir una firma
por Cliente — IT, Cliente — RRHH y Spec Architect.

Solo actualiza `lifecycle.gate_3_client_uat` una vez. No cambia el estado: el paso a `RELEASED`
se hace después del merge con `set_status`.

    uv run python -m scripts.showcase.registrar_aceptacion --feature FEAT-001 \
        --recibo-ref UAT-123 --recibo-sha256 <sha256> [--rechazada]
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import UTC, datetime

from scripts.sfgf.gate2_registro import RegistroError, validar_reporte_gate2_aprobado
from scripts.sfgf.helpers import find_spec, load_yaml, write_yaml

_RECIBO_REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")
_SHA256 = re.compile(r"[0-9a-f]{64}")


def _validar_recibo(recibo_ref: str, recibo_sha256: str) -> bool:
    return bool(_RECIBO_REF.fullmatch(recibo_ref) and _SHA256.fullmatch(recibo_sha256))


def _ya_registrada(uat: dict[str, object]) -> bool:
    return bool(
        uat.get("accepted")
        or uat.get("accepted_at")
        or uat.get("accepted_by")
        or uat.get("receipt_ref")
        or uat.get("receipt_sha256")
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--feature", required=True)
    parser.add_argument(
        "--recibo-ref",
        required=True,
        help="identificador opaco del recibo UAT inmutable y con acceso controlado",
    )
    parser.add_argument(
        "--recibo-sha256",
        required=True,
        help="digest SHA-256 en hexadecimal del recibo UAT",
    )
    parser.add_argument("--rechazada", action="store_true", help="la sesión no aceptó la Feature")
    args = parser.parse_args()
    if not _validar_recibo(args.recibo_ref, args.recibo_sha256):
        print("error: el recibo exige un identificador opaco y un SHA-256 hexadecimal", file=sys.stderr)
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
    try:
        validar_reporte_gate2_aprobado(spec, lc, args.feature)
    except RegistroError as exc:
        print(f"error: no hay evidencia Gate 2 registrada y APPROVED: {exc}", file=sys.stderr)
        return 1
    uat = lc.setdefault("gate_3_client_uat", {})
    if _ya_registrada(uat):
        print(f"error: {args.feature} ya tiene un recibo UAT registrado e inmutable", file=sys.stderr)
        return 1
    ahora = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    uat.update(
        accepted=not args.rechazada,
        accepted_at=ahora,
        receipt_ref=args.recibo_ref,
        receipt_sha256=args.recibo_sha256,
    )
    write_yaml(meta_path, meta)
    resultado = "RECHAZADA (va a triage)" if args.rechazada else "aceptada"
    print(f"[uat] {args.feature} {resultado}; recibo registrado")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
