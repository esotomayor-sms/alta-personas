"""Genera `docs/datos/der.md` desde los modelos SQLAlchemy del producto.

Uso: python -m scripts.sfgf.gen_der [--check]

El producto declara en `[tool.sfgf]` de su `pyproject.toml` dónde están sus tablas
(ver `config.py`). Si el producto no declara ninguna tabla, se genera un placeholder; si no se
puede importar lo declarado, falla: un DER vacío por un error de importación ocultaría el defecto.

Origen: el tooling del piloto. Parametrizado:
los dos tenían escrito el paquete del producto.
"""

from __future__ import annotations

import argparse
import importlib
import sys
from typing import Any

from .config import ConfigError, importar_objeto, leer_config, paquete
from .helpers import repo_root


def _placeholder() -> str:
    return "\n".join(
        [
            "# Modelo de Datos (DER)",
            "",
            "> Generado por `gen_der.py`.",
            "",
            "Aún no hay tablas declaradas.",
            "",
            "```mermaid",
            "erDiagram",
            "    %% se completa al declarar los modelos ORM",
            "```",
            "",
        ]
    )


def _metadata(config: dict[str, str]) -> Any:
    pkg = paquete(config)
    # Importar el módulo de tablas las registra en la metadata (si no, el DER saldría vacío).
    modulo_tablas = config.get("tables", f"{pkg}.tables")
    try:
        importlib.import_module(modulo_tablas)
    except ImportError as exc:
        raise ConfigError(
            f"no se pudo importar el módulo de tablas {modulo_tablas!r}: {exc}"
        ) from exc
    return importar_objeto(config.get("metadata", f"{pkg}.shared.db:metadata"))


def _render(metadata: Any) -> str:
    if not metadata.tables:
        return _placeholder()
    lines = [
        "# Modelo de Datos (DER)",
        "",
        "> Generado por `gen_der.py` desde los modelos SQLAlchemy. No editar a mano.",
        "",
        "```mermaid",
        "erDiagram",
    ]
    tablas = sorted(metadata.tables.values(), key=lambda t: t.name)
    for table in tablas:
        lines.append(f"    {table.name} {{")
        for col in table.columns:
            marca = (
                "PK"
                if col.primary_key
                else ("FK" if col.foreign_keys else ("UQ" if col.unique else ""))
            )
            lines.append(f"        {col.type} {col.name} {marca}".rstrip())
        lines.append("    }")
    vistas: set[tuple[str, str]] = set()
    for table in tablas:
        for fk in sorted(table.foreign_keys, key=lambda f: (f.column.table.name, f.parent.name)):
            padre = fk.column.table.name
            if (padre, table.name) not in vistas:
                vistas.add((padre, table.name))
                lines.append(f"    {padre} ||--o{{ {table.name} : tiene")
    lines += ["```", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        contenido = _render(_metadata(leer_config()))
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    destino = repo_root() / "docs" / "datos" / "der.md"
    if args.check:
        if not destino.is_file():
            print("error: der.md no existe. Ejecutá gen_der.py", file=sys.stderr)
            return 1
        if destino.read_text(encoding="utf-8") != contenido:
            print("error: der.md desactualizado", file=sys.stderr)
            return 1
        return 0
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(contenido, encoding="utf-8")
    print(f"[der] {destino.relative_to(repo_root())} generado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
