"""Abre una versión nueva de la spec de una Feature que vuelve a `SPECIFYING` (Change Request).

Uso, con la Feature ya en `SPECIFYING` (antes: `set_status --to BLOCKED` y `--to SPECIFYING`):
    python -m scripts.sfgf.open_spec_version --feature FEAT-002 --version 1.1.0 \\
        --reason "Change Request: el límite de reintentos pasa a 5"

Qué hace, y nada más:
- exige que la versión nueva sea semánticamente mayor que `spec_version` y que `requirements.md`
  declare hoy esa versión anterior;
- archiva en `historial/<versión anterior>/` la auditoría spec-only y su evidencia (si existen),
  las firmas y el hash del Gate 1 anterior (`gate1-firmas.yaml`) y el motivo
  (`cambio-de-version.md`);
  nunca borra evidencia, y falla si ese destino ya existe;
- escribe la versión nueva en el encabezado de `requirements.md` y en `spec_version`;
- borra las condiciones activas del Gate 1: firmas, `requirements_sha256` y `ears_analysis_clean`;
- regenera el mapa de Features.

No crea firmas, no aprueba el Change Request y no toca `design.md`, `tasks.md` ni artefactos de
workflows abortados. El análisis de requisitos queda donde está: ya no vale porque el hash de
`requirements.md` cambia. Después se corrige el contrato, se vuelve a analizar, se audita si se
quiere y las personas autorizadas ejecutan `sign_gate1`.
Salida: 0 = abierta, 1 = no se puede abrir, 2 = error de uso.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
import unicodedata

from .auditoria_spec import ARCHIVO as ARCHIVO_AUDITORIA
from .auditoria_spec import EVIDENCIA
from .gen_feature_map import MapaError, regenerar
from .helpers import find_spec, load_yaml, write_yaml
from .identidad import resolver

_SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
_ENCABEZADO = re.compile(r"(\*\*Versi[oó]n\*\*:\s*`)(\d+\.\d+\.\d+)(`)")
_MAX_MOTIVO = 300
_FIRMA_VACIA: dict[str, object] = {
    "client_approved": False,
    "client_approver": "",
    "client_approved_at": None,
    "architect_approved": False,
    "architect_approver": "",
    "architect_approved_at": None,
}


def _version(texto: str) -> tuple[int, int, int] | None:
    m = _SEMVER.match(texto)
    return (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--feature", required=True)
    parser.add_argument("--version", required=True, help="versión nueva, X.Y.Z")
    parser.add_argument("--reason", required=True, help="motivo del Change Request")
    args = parser.parse_args()

    nueva = _version(args.version)
    motivo = args.reason.strip()
    if nueva is None:
        parser.error("--version tiene que ser X.Y.Z")
    if (
        not motivo
        or len(motivo) > _MAX_MOTIVO
        or any(unicodedata.category(c) == "Cc" for c in motivo)
    ):
        parser.error(f"--reason: una línea, de 1 a {_MAX_MOTIVO} caracteres, sin control")

    spec = find_spec(args.feature)
    if spec is None:
        print(f"error: no existe la spec de {args.feature}", file=sys.stderr)
        return 2
    meta_path = spec / "feature-meta.yaml"
    meta = load_yaml(meta_path)
    lifecycle = meta.setdefault("lifecycle", {})
    if lifecycle.get("status") != "SPECIFYING":
        print(
            f"error: {args.feature} está en {lifecycle.get('status')}; una versión nueva se abre "
            "en "
            "SPECIFYING (antes: set_status --to BLOCKED y --to SPECIFYING)",
            file=sys.stderr,
        )
        return 1
    anterior = str(lifecycle.get("spec_version"))
    previa = _version(anterior)
    if previa is None or nueva <= previa:
        print(
            f"error: la versión nueva ({args.version}) tiene que ser mayor que {anterior}",
            file=sys.stderr,
        )
        return 1
    requisitos = spec / "requirements.md"
    texto = requisitos.read_text(encoding="utf-8")
    declarada = _ENCABEZADO.search(texto)
    if declarada is None or declarada.group(2) != anterior:
        print(
            f"error: requirements.md declara {declarada.group(2) if declarada else 'ninguna'} y el "
            f"meta {anterior}: igualalas antes de abrir una versión nueva",
            file=sys.stderr,
        )
        return 1
    destino = spec / "historial" / anterior
    if destino.exists():
        print(
            f"error: {destino.relative_to(spec)} ya existe: no se pisa evidencia", file=sys.stderr
        )
        return 1

    identidad = resolver()
    quien = identidad.para_firma() if identidad else "desconocido"
    ahora = dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    destino.mkdir(parents=True)
    archivados = []
    for origen in (
        spec / ARCHIVO_AUDITORIA,
        spec / f"{EVIDENCIA}.md",
        spec / f"{EVIDENCIA}.json",
    ):
        if origen.is_file():
            origen.rename(destino / origen.name)
            archivados.append(origen.name)
    write_yaml(
        destino / "gate1-firmas.yaml",
        {
            "spec_version": anterior,
            "requirements_sha256": lifecycle.get("requirements_sha256", ""),
            "ears_analysis_clean": bool(lifecycle.get("ears_analysis_clean")),
            "gate_1_spec_signoff": lifecycle.get("gate_1_spec_signoff") or {},
        },
    )
    (destino / "cambio-de-version.md").write_text(
        f"# Cambio de versión — {args.feature}\n"
        f"- **De**: `{anterior}`\n- **A**: `{args.version}`\n"
        f"- **Abierto**: {ahora} por {quien}\n\n## Motivo\n{motivo}\n",
        encoding="utf-8",
    )

    requisitos.write_text(
        _ENCABEZADO.sub(rf"\g<1>{args.version}\g<3>", texto, count=1), encoding="utf-8"
    )
    lifecycle["spec_version"] = args.version
    lifecycle["ears_analysis_clean"] = False
    lifecycle["requirements_sha256"] = ""
    lifecycle["gate_1_spec_signoff"] = dict(_FIRMA_VACIA)
    write_yaml(meta_path, meta)
    try:
        regenerar()
    except MapaError as exc:
        print(f"error: la versión se abrió pero el mapa no se regeneró: {exc}", file=sys.stderr)
        return 1
    print(
        f"[spec] {args.feature}: versión {anterior} → {args.version} abierta; archivado en "
        f"{destino.relative_to(spec)}/ ({', '.join([*archivados, 'gate1-firmas.yaml'])})."
    )
    print(
        "Siguiente paso: corregir el contrato, registrar_analisis y sign_gate1 "
        "(la auditoría es opcional)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
