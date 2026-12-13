"""Guion UAT ficticio para FEAT-000; no ejecuta Gate 2 ni cambia metadata."""
from __future__ import annotations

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
def main() -> int:
    for index, paso in enumerate(PASOS, 1):
        print(f"Paso {index}: {paso.titulo} ({', '.join(paso.clausulas)})")
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
