"""Frena el Gate 2 en CI cuando un mismo commit acumula incidentes de infraestructura seguidos.

Un incidente (esquema 1.3: un auditor del Gatekeeper falló o no cubrió lo obligatorio) no cuenta un
intento, así que nada lo limita: con el proveedor caído, cada re-run vuelve a llamar al modelo y a
gastar cuota. Este control corre en `gate.yml` **antes** de llamar al modelo y cuenta los incidentes
seguidos del commit en los artefactos `gate-report-intento-N` de GitHub (el repositorio no guarda
nada: commitear un incidente cambiaría HEAD y volvería a disparar la evaluación).

Uso (en CI, con `GH_TOKEN` y `GH_REPO`):
    python -m scripts.sfgf.frenar_incidentes --feature FEAT-002 [--maximo 3] [--commit SHA] \\
        >> "$GITHUB_OUTPUT"

Escribe en la salida estándar solo `frenado=true|false`; los avisos van a la salida de error.
`--maximo` es la cantidad de incidentes seguidos a partir de la cual se frena (por defecto 3);
`0` desactiva el freno. Para seguir tras un freno: un commit nuevo (la racha es por commit) o subir
la variable `GATEKEEPER_MAX_INCIDENTES` del repositorio.

El freno falla **abierto**: si `gh` o la lista de artefactos no responde, avisa y no frena, porque
su fin es ahorrar cuota y no bloquear una corrida legítima. Salida: 0 = se decidió (mirá
`frenado`), 2 = error de uso.
"""

from __future__ import annotations

import argparse
import sys

from .gate2_registro import (
    MAX_INCIDENTES_POR_DEFECTO,
    RegistroError,
    commit_actual,
    racha_de_incidentes,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--feature", required=True)
    parser.add_argument("--commit", help="commit evaluado (por defecto, HEAD)")
    parser.add_argument(
        "--maximo",
        default=str(MAX_INCIDENTES_POR_DEFECTO),
        help="incidentes seguidos a partir de los cuales se frena; 0 desactiva el freno",
    )
    args = parser.parse_args()
    if not args.maximo.isdigit():
        print(
            f"error: --maximo debe ser un entero mayor o igual a 0 y llegó {args.maximo!r}",
            file=sys.stderr,
        )
        return 2
    maximo = int(args.maximo)
    if maximo == 0:
        print("frenado=false")
        return 0
    try:
        commit = args.commit or commit_actual()
        racha = racha_de_incidentes(commit, args.feature, maximo)
    except RegistroError as exc:
        print(
            f"::warning::no se pudieron contar los incidentes seguidos ({exc}): el Gate 2 corre "
            "igual",
            file=sys.stderr,
        )
        print("frenado=false")
        return 0
    if racha.corte:
        print(f"[gate2] el conteo de incidentes seguidos se corta: {racha.corte}", file=sys.stderr)
    if racha.incidentes >= maximo:
        print(
            f"::error::{args.feature}: el commit {commit[:12]} acumula {racha.incidentes} "
            f"incidentes de infraestructura seguidos (máximo {maximo}). No se vuelve a llamar al "
            "modelo. Revisá el proveedor y los reportes `gate-report-intento-N` de la corrida; "
            "para seguir, hacé un commit nuevo o subí la variable GATEKEEPER_MAX_INCIDENTES.",
            file=sys.stderr,
        )
        print("frenado=true")
    else:
        print(
            f"[gate2] incidentes seguidos sobre {commit[:12]}: {racha.incidentes}", file=sys.stderr
        )
        print("frenado=false")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
