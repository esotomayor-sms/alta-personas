"""Exporta el OpenAPI de la app del producto a `docs/api/openapi.yaml`.

Uso: python -m scripts.sfgf.gen_openapi [--check]

El producto declara en `[tool.sfgf]` su `app_factory` (`modulo:callable`, sin argumentos; por
defecto `<package>.app:crear_app`). Ese callable arma la app con valores efímeros (secreto de
firma aleatorio, base en memoria): el tooling no conoce la configuración del producto y el secreto
no sale de ahí. Si no se puede importar la app, falla: exportar un contrato vacío ocultaría
el defecto.

Origen: el tooling del piloto. Parametrizado:
los dos tenían escrito el paquete del producto.
"""

from __future__ import annotations

import argparse
import sys

import yaml

from .config import ConfigError, importar_objeto, leer_config, paquete
from .helpers import repo_root


def _openapi(config: dict[str, str]) -> dict[str, object]:
    fabrica = importar_objeto(config.get("app_factory", f"{paquete(config)}.app:crear_app"))
    spec = fabrica().openapi()
    if not isinstance(spec, dict):
        raise ConfigError("la app_factory devolvió una app cuyo openapi() no es un dict")
    return spec


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        spec = _openapi(leer_config())
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    contenido = yaml.safe_dump(spec, sort_keys=False, allow_unicode=True)
    destino = repo_root() / "docs" / "api" / "openapi.yaml"
    if args.check:
        if not destino.is_file():
            print("error: openapi.yaml no existe. Ejecutá gen_openapi.py", file=sys.stderr)
            return 1
        if destino.read_text(encoding="utf-8") != contenido:
            print("error: openapi.yaml desactualizado", file=sys.stderr)
            return 1
        return 0
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(contenido, encoding="utf-8")
    print(f"[openapi] {destino.relative_to(repo_root())} exportado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
