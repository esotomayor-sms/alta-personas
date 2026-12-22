"""Decide si una rama necesita el Gate 2 y rechaza las que se lo saltearían.

Uso (en CI, con el nombre de la rama pasado por el entorno, nunca interpolado en el shell):

    python -m scripts.sfgf.gate_scope --head-ref "$HEAD_REF" --base "origin/$BASE_REF"
    python -m scripts.sfgf.gate_scope --head-ref "$HEAD_REF" --feature-only

Imprime `feature=<ID>` (o `feature=` vacío si no corresponde Gate 2), listo para `$GITHUB_OUTPUT`.
Con una Feature agrega `resultado_registrado=true|false`: `true` si HEAD solo suma archivos de
resultado a un commit cuyo Gate 2 ya está registrado (`registrar_gate2`); entonces `gate.yml`
verifica el registro con `verificar_gate2` en vez de volver a llamar al modelo.
El ID sale de una expresión regular acotada (`FEAT-NNN` o `BUG-NNN`), así que el valor impreso no
puede llevar caracteres de shell aunque el nombre de la rama sea malicioso.

Reglas:
- `feat/FEAT-NNN-…` y `fix/FEAT-NNN-…` / `fix/BUG-NNN-…`: Gate 2 sobre esa Feature.
- `spec/FEAT-NNN-…`: el PR de la spec, separado del de implementación; no lleva Gate 2 (todavía no
  hay código que auditar) y no puede tocar `src/` ni la evidencia (`_EVIDENCIA`).
- Cualquier otra rama pasa sin Gate 2 SOLO si no toca `src/`, `.kiro/specs/` ni la evidencia
  (`tests/`, el guion del Gate 3, y la semilla, el `Dockerfile` y el `compose.yaml` de la
  preview). Si los toca, falla: antes, `gate.yml` omitía el Gate 2 con el job en verde ante una
  rama sin Feature, y un PR con otro nombre de rama esquivaba el control si el job era un status
  check obligatorio. `scripts/sfgf/` (incluida la preview común) y el resto del kit del Gate 3
  (tooling que se prueba en SF-GF), `.github/` y la configuración quedan fuera de este control y
  los cuida CODEOWNERS.
Salida: 0 = OK, 1 = rama que toca código o specs sin pasar por el Gate 2, 2 = error de uso o de git.
"""

from __future__ import annotations

import argparse
import subprocess
import sys

from .gate2_registro import resultado_registrado
from .helpers import FEATURE_RE

_CON_GATE = {"feat", "fix"}
_SOLO_SPEC = {"spec"}
# Del kit del Gate 3, solo el guion es evidencia de la Feature (sus pasos los escribe cada Feature);
# `planilla.py` y `registrar_aceptacion.py` son tooling del framework, como `scripts/sfgf/`.
# Lo que define qué ve el cliente en la preview también es evidencia: la imagen, el compose y la
# semilla del producto (el código común de la preview, `scripts/sfgf/preview.py`, es tooling).
_EVIDENCIA = (
    "tests/",
    "scripts/showcase/guion.py",
    "scripts/preview/",
    "Dockerfile",
    "compose.yaml",
)
_SENSIBLES = ("src/", ".kiro/specs/", *_EVIDENCIA)
_SENSIBLES_EN_SPEC = ("src/", *_EVIDENCIA)


def feature_de_la_rama(head_ref: str) -> str | None:
    """`FEAT-NNN`/`BUG-NNN` si la rama es `feat/…` o `fix/…` con un identificador; si no, `None`."""
    prefijo, _, resto = head_ref.partition("/")
    if prefijo not in _CON_GATE:
        return None
    coincidencia = FEATURE_RE.match(resto)
    return coincidencia.group(1) if coincidencia else None


def _archivos_cambiados(base: str) -> list[str]:
    for ref in (base, "HEAD"):
        proc = subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise ValueError(f"no existe la referencia {ref!r}; ¿se clonó el historial completo?")
    proc = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise ValueError(f"git diff contra {base!r} falló: {proc.stderr.strip()}")
    return [linea for linea in proc.stdout.splitlines() if linea]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--head-ref", required=True)
    parser.add_argument("--base", help="rama base del PR, por ejemplo origin/main")
    parser.add_argument(
        "--feature-only",
        action="store_true",
        help="solo imprime la Feature de la rama (sin git); no falla nunca",
    )
    args = parser.parse_args()

    feature = feature_de_la_rama(args.head_ref)
    if feature:
        print(f"feature={feature}")
        if not args.feature_only:
            registrado = "true" if resultado_registrado(feature) else "false"
            print(f"resultado_registrado={registrado}")
        return 0
    if args.feature_only:
        print("feature=")
        return 0
    if not args.base:
        print("error: hace falta --base (o --feature-only)", file=sys.stderr)
        return 2

    try:
        cambiados = _archivos_cambiados(args.base)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    prefijo = args.head_ref.partition("/")[0]
    sensibles = _SENSIBLES_EN_SPEC if prefijo in _SOLO_SPEC else _SENSIBLES
    tocados = [a for a in cambiados if a.startswith(sensibles)]
    if tocados:
        print(
            f"error: la rama {args.head_ref!r} toca código, tests o specs "
            "sin pasar por el Gate 2:\n  "
            + "\n  ".join(tocados[:10])
            + "\nUna rama que cambia src/, .kiro/specs/, tests/ o la preview del producto "
            "debe llamarse "
            "feat/FEAT-NNN-… o "
            "fix/BUG-NNN-… (Gate 2 sobre esa Feature); si solo cambia la spec, spec/FEAT-NNN-….",
            file=sys.stderr,
        )
        return 1
    print("feature=")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
