"""Registra el resultado del análisis de requisitos, atado a la versión que se analizó.

Uso:
    python -m scripts.sfgf.registrar_analisis --feature FEAT-002 \\
        --fuente "Analyze Requirements" --hallazgos-abiertos 0 --resumen "Sin hallazgos abiertos."

Escribe `analisis-requisitos.md` en la carpeta de la spec con el hash SHA-256 y la versión de
`requirements.md` en ese momento, la fuente del análisis, cuántos hallazgos quedan abiertos, el
resumen y quién lo registró. `sign_gate1` solo da por limpio el análisis si ese hash coincide con el
de `requirements.md` y no quedan hallazgos abiertos: un cambio posterior lo invalida.

No modifica `requirements.md` ni `feature-meta.yaml`. Salida: 0 = registrado, 2 = error de uso.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import re
import sys

from .helpers import find_spec
from .identidad import resolver

ARCHIVO = "analisis-requisitos.md"
_MAX_RESUMEN = 2000


def sha256_de(texto: bytes) -> str:
    return hashlib.sha256(texto).hexdigest()


def _entero_no_negativo(texto: str) -> int:
    try:
        valor = int(texto)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{texto!r} no es un entero") from exc
    if valor < 0:
        raise argparse.ArgumentTypeError("debe ser 0 o más")
    return valor


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--feature", required=True)
    parser.add_argument("--fuente", required=True, help="cómo se hizo el análisis")
    parser.add_argument("--hallazgos-abiertos", type=_entero_no_negativo, required=True)
    parser.add_argument("--resumen", required=True)
    args = parser.parse_args()

    resumen = args.resumen.strip()
    fuente = args.fuente.strip()
    if not resumen or len(resumen) > _MAX_RESUMEN or not fuente:
        print(
            f"error: --fuente y --resumen son obligatorios (el resumen, hasta {_MAX_RESUMEN} "
            "caracteres)",
            file=sys.stderr,
        )
        return 2
    spec = find_spec(args.feature)
    if spec is None:
        print(f"error: no existe la spec de {args.feature}", file=sys.stderr)
        return 2
    requisitos = spec / "requirements.md"
    if not requisitos.is_file():
        print(f"error: {args.feature} no tiene requirements.md", file=sys.stderr)
        return 2

    contenido = requisitos.read_bytes()
    texto = contenido.decode("utf-8", errors="replace")
    version = re.search(r"\*\*Versi[oó]n\*\*:\s*`(\d+\.\d+\.\d+)`", texto)
    identidad = resolver()
    quien = identidad.para_firma() if identidad else "desconocido"
    ahora = dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    (spec / ARCHIVO).write_text(
        f"# Análisis de requisitos — {args.feature}\n"
        f"- **Versión analizada**: `{version.group(1) if version else 'sin declarar'}`\n"
        f"- **requirements_sha256**: `{sha256_de(contenido)}`\n"
        f"- **Fuente**: {fuente}\n"
        f"- **Hallazgos abiertos**: {args.hallazgos_abiertos}\n"
        f"- **Registrado**: {ahora} por {quien}\n"
        f"\n## Resumen\n{resumen}\n",
        encoding="utf-8",
    )
    print(
        f"[analisis] {args.feature}: {args.hallazgos_abiertos} hallazgo(s) abierto(s) registrados."
    )
    if args.hallazgos_abiertos:
        print("El análisis no habilita el Gate 1 mientras queden hallazgos abiertos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
