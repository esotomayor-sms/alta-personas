"""Chequeo estático del contrato de una Feature (`requirements.md`, `design.md`, `tasks.md`).

Uso: python -m scripts.sfgf.lint_spec --feature FEAT-XXX [--cierre]
     python -m scripts.sfgf.lint_spec --all

Verifica, de forma determinista, lo que hoy descubre una persona o un auditor tarde:

1. Cada cláusula usa un patrón EARS (`THE…SHALL`, `WHEN…THE…SHALL`, `WHILE…`, `IF…THEN THE…SHALL`,
   `WHERE…`). Las palabras clave pueden ir entre backticks.
2. Los `REQ-*` y los `PROP-*` son únicos.
3. Las propiedades están en el formato que el Gatekeeper extrae (fila de tabla) y hay al menos una.
4. Toda propiedad cita al menos un requisito, y todo requisito citado (en `design.md` o `tasks.md`)
   existe.
5. Toda cláusula aparece en `design.md` (en una propiedad, la tabla de archivos o un párrafo de
   verificación).
6. Con `--cierre`: los archivos de test que cita `tasks.md` existen (se exige al cerrar la
   construcción, no mientras se redacta la spec).

Las reglas se calibraron con el producto del ciclo anterior (114 cláusulas y 43 propiedades): cero
falsos positivos. Salida: 0 = OK, 1 = errores en el contrato, 2 = error de uso.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

from .contrato import (
    PROP_CUALQUIERA,
    REQ_CUALQUIERA,
    Contrato,
    cargar,
    cubre,
    es_ears,
    padres,
    padres_implicitos,
)
from .helpers import find_spec, load_yaml, repo_root, spec_dirs

_ARCHIVO_DE_TEST = re.compile(r"\btests/[\w./-]+?\.py\b")


def _repetidos(ids: list[str]) -> list[str]:
    return sorted(i for i, n in Counter(ids).items() if n > 1)


def _existe(id_: str, definidos: set[str], padres_: set[str]) -> bool:
    """Existe si es una cláusula o el padre (explícito o deducido) de alguna."""
    return id_ in definidos or id_ in padres_


def revisar(contrato: Contrato, raiz: Path, *, cierre: bool = False) -> list[str]:
    """Errores del contrato (lista vacía si está bien)."""
    errores = [f"falta {nombre} o no se puede leer" for nombre in contrato.faltan]
    clausulas = contrato.clausulas()
    ids = [c.id for c in clausulas]
    hijos = padres(ids)
    definidos = set(ids)
    padres_validos = hijos | padres_implicitos(ids)

    if "requirements.md" not in contrato.faltan and not clausulas:
        errores.append(
            "requirements.md no tiene ninguna cláusula identificable: cada criterio EARS debe ser "
            "una línea de lista que empiece por su ID (`- **`REQ-01.1`**: …`)"
        )
    for clausula in clausulas:
        if clausula.id not in hijos and not es_ears(clausula.linea):
            errores.append(
                f"{clausula.id} no usa un patrón EARS (THE…SHALL, WHEN…THE…SHALL, WHILE…, "
                "IF…THEN THE…SHALL o WHERE…): "
                f"{clausula.linea.strip()[:90]}"
            )
    errores += [f"{i} está repetida en requirements.md" for i in _repetidos(ids)]

    if "design.md" not in contrato.faltan:
        errores += _revisar_diseno(contrato, definidos, hijos, padres_validos)
    if "tasks.md" not in contrato.faltan:
        citados = set(REQ_CUALQUIERA.findall(contrato.tasks))
        errores += [
            f"tasks.md cita {i}, que no existe en requirements.md"
            for i in sorted(citados)
            if not _existe(i, definidos, padres_validos)
        ]
        if cierre:
            errores += [
                f"tasks.md cita {ruta}, que no existe"
                for ruta in sorted(set(_ARCHIVO_DE_TEST.findall(contrato.tasks)))
                if not (raiz / ruta).is_file()
            ]
    return errores


def _revisar_diseno(
    contrato: Contrato, definidos: set[str], hijos: set[str], padres_validos: set[str]
) -> list[str]:
    errores: list[str] = []
    propiedades = contrato.propiedades()
    ids_prop = [p.id for p in propiedades]
    errores += [f"{i} está repetida en design.md" for i in _repetidos(ids_prop)]

    mencionadas = set(PROP_CUALQUIERA.findall(contrato.design))
    for id_ in sorted(mencionadas - set(ids_prop)):
        errores.append(
            f"{id_} se menciona en design.md pero no está definida como fila de tabla "
            "(`| **`PROP-01`** | tipo | requisitos | enunciado | estrategia |`): el Gatekeeper "
            "solo extrae filas de tabla, así que no exigiría ningún test para ella"
        )
    if not propiedades and not mencionadas:
        errores.append("design.md no declara ninguna propiedad (PROP-XX) de correctitud")

    for propiedad in propiedades:
        citados = propiedad.requisitos
        if not citados:
            errores.append(f"{propiedad.id} no cita ningún requisito (REQ-*) en su fila")
        errores += [
            f"{propiedad.id} cita {i}, que no existe en requirements.md"
            for i in citados
            if not _existe(i, definidos, padres_validos)
        ]

    en_diseno = set(REQ_CUALQUIERA.findall(contrato.design))
    errores += [
        f"{i} no se menciona en design.md (ni en una propiedad, ni en la tabla de archivos, "
        "ni en un párrafo de verificación)"
        for i in sorted(definidos - hijos)
        if not cubre(i, en_diseno)
    ]
    return errores


def _revisar_feature(spec: Path, *, cierre: bool) -> tuple[str, list[str], str]:
    contrato = cargar(spec)
    errores = revisar(contrato, repo_root(), cierre=cierre)
    resumen = f"{len(contrato.clausulas())} cláusulas y {len(contrato.propiedades())} propiedades"
    return spec.name, errores, resumen


def _especificadas() -> list[Path]:
    """Features con contrato que revisar: las que están en DISCOVERY todavía no tienen spec."""
    return [
        s
        for s in spec_dirs()
        if (load_yaml(s / "feature-meta.yaml").get("lifecycle") or {}).get("status") != "DISCOVERY"
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0] if __doc__ else None)
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--feature")
    grupo.add_argument("--all", action="store_true", help="todas las Features salvo las DISCOVERY")
    parser.add_argument("--cierre", action="store_true", help="exige que existan los tests citados")
    args = parser.parse_args()

    if args.all:
        specs = _especificadas()
    else:
        spec = find_spec(args.feature)
        if spec is None:
            print(f"error: no existe la spec de {args.feature}", file=sys.stderr)
            return 2
        specs = [spec]

    if args.all and not specs:
        print("[lint_spec] ninguna Feature para revisar (todas están en DISCOVERY).")
        return 0
    fallo = False
    for spec in specs:
        nombre, errores, resumen = _revisar_feature(spec, cierre=args.cierre)
        if errores:
            fallo = True
            print(
                f"Errores en el contrato de {nombre}:\n- " + "\n- ".join(errores), file=sys.stderr
            )
        else:
            print(f"[lint_spec] {nombre}: {resumen}, sin errores.")
    if args.all:
        print(f"[lint_spec] {len(specs)} Feature(s) revisada(s).")
    return 1 if fallo else 0


if __name__ == "__main__":
    raise SystemExit(main())
