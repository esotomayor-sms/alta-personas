"""Guion UAT ficticio para FEAT-000; no ejecuta Gate 2 ni cambia metadata."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Paso:
    titulo: str
    clausulas: tuple[str, ...]


PASOS = (
    Paso("Health y Alta válida con datos ficticios", ("FEAT-000:REQ-01.1",)),
    Paso("Documento duplicado responde conflicto", ("FEAT-000:REQ-01.2",)),
    Paso("Validación estricta sin reflejar entrada", ("FEAT-000:REQ-01.3",)),
    Paso("Mayoría de edad y fecha no futura", ("FEAT-000:REQ-01.4",)),
)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--pausa", action="store_true", help="espera confirmación entre pasos del guion"
    )
    parser.add_argument(
        "--no-interactivo",
        action="store_true",
        help="omite las pausas para ejecuciones automatizadas",
    )
    args = parser.parse_args(argv)
    for index, paso in enumerate(PASOS, 1):
        print(f"Paso {index}: {paso.titulo} ({', '.join(paso.clausulas)})")
        if args.pausa and not args.no_interactivo and index < len(PASOS):
            input("Presione Enter para continuar con el siguiente paso... ")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
