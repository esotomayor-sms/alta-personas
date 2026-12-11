"""Abre una nueva versión de una spec para un Change Request.

Uso:
    python -m scripts.sfgf.open_spec_version --feature FEAT-002 --version 1.1.0 \
        --reason "Corrección de auditoría"

Solo se ejecuta tras llevar la Feature a BLOCKED y volverla a SPECIFYING. Conserva la evidencia
anterior bajo `historial/<versión>/`, incrementa la versión declarada, e invalida las firmas y la
auditoría del Gate 1. No firma ni aprueba nada.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

from .helpers import find_spec, load_yaml, write_yaml

_VERSION = re.compile(r"^\d+\.\d+\.\d+$")
_HEADER = re.compile(r"(\*\*Versi[oó]n\*\*:\s*`)\d+\.\d+\.\d+(`)")
_ARCHIVABLES = ("auditoria-spec.md", "auditoria-spec-evidencia.md", "auditoria-spec-evidencia.json")


def _versiones(version: str) -> tuple[int, int, int]:
    return tuple(int(part) for part in version.split("."))  # type: ignore[return-value]


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--feature", required=True)
    parser.add_argument("--version", required=True, help="nueva versión semántica X.Y.Z")
    parser.add_argument("--reason", required=True, help="motivo breve del Change Request")
    args = parser.parse_args()

    if not _VERSION.fullmatch(args.version):
        print("error: --version debe tener formato X.Y.Z", file=sys.stderr)
        return 2
    reason = args.reason.strip()
    if not reason or "\n" in reason or "\r" in reason or len(reason) > 300:
        print("error: --reason debe ser una línea de 1 a 300 caracteres", file=sys.stderr)
        return 2
    spec = find_spec(args.feature)
    if spec is None:
        print(f"error: no existe la spec de {args.feature}", file=sys.stderr)
        return 2
    meta_path = spec / "feature-meta.yaml"
    meta = load_yaml(meta_path)
    lifecycle = meta.setdefault("lifecycle", {})
    old_version = str(lifecycle.get("spec_version", ""))
    if lifecycle.get("status") != "SPECIFYING":
        print("error: abrir una versión exige que la Feature esté en SPECIFYING", file=sys.stderr)
        return 1
    if not _VERSION.fullmatch(old_version) or _versiones(args.version) <= _versiones(old_version):
        print(
            f"error: la nueva versión {args.version} debe ser mayor que la actual {old_version}",
            file=sys.stderr,
        )
        return 1
    requirements = spec / "requirements.md"
    text = requirements.read_text(encoding="utf-8")
    if not _HEADER.search(text):
        print("error: requirements.md no declara una versión en el encabezado", file=sys.stderr)
        return 1
    archive = spec / "historial" / old_version
    if archive.exists():
        print(f"error: ya existe el historial de la versión {old_version}; no se sobrescribe", file=sys.stderr)
        return 1

    archive.mkdir(parents=True)
    for name in _ARCHIVABLES:
        source = spec / name
        if source.exists():
            shutil.move(str(source), archive / name)
    (archive / "gate1-signoff.yaml").write_text(
        "# Firmas invalidadas al abrir una nueva versión de la spec.\n"
        f"previous_spec_version: {old_version}\n"
        f"change_request_reason: {reason!r}\n"
        "gate_1_spec_signoff:\n",
        encoding="utf-8",
    )
    # Store the exact prior declaration without retaining it as an active signature.
    previous = lifecycle.get("gate_1_spec_signoff") or {}
    with (archive / "gate1-signoff.yaml").open("a", encoding="utf-8") as fh:
        for key, value in previous.items():
            fh.write(f"  {key}: {value!r}\n")

    requirements.write_text(_HEADER.sub(rf"\g<1>{args.version}\g<2>", text, count=1), encoding="utf-8")
    lifecycle["spec_version"] = args.version
    lifecycle["requirements_sha256"] = ""
    lifecycle["ears_analysis_clean"] = False
    lifecycle["gate_1_spec_signoff"] = {
        "client_approved": False,
        "client_approver": "",
        "client_approved_at": None,
        "architect_approved": False,
        "architect_approver": "",
        "architect_approved_at": None,
        "mode": None,
    }
    write_yaml(meta_path, meta)
    print(
        f"[spec-version] {args.feature}: {old_version} → {args.version}; "
        "firmas y auditoría del Gate 1 invalidadas."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
