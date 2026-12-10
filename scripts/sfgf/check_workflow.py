"""Verifica que constructor y revisores internos del workflow sean de familias de modelos distintas.

Uso:
    python -m scripts.sfgf.check_workflow [--workflow RUTA] [--familias RUTA] [--plantilla]

El framework exige revisores "de otras familias, distintas del constructor y entre sí". Kiro hereda
el modelo de la sesión que lanza la corrida cuando un paso no fija `modelId`, y `validate_workflow`
(herramienta de Kiro) solo avisa si un ID es inválido: nada comprobaba la diversidad.

Reglas (modo producto):
- Todo paso `wf-coder` y `semantic_reviewer` fija `modelId`.
- Ningún `modelId` es un marcador de la plantilla (`MODEL_CODER`, `MODEL_A`, `MODEL_B`).
- Se conoce la familia de cada modelo (tabla por prefijo; ampliable con `--familias`). Un modelo de
  familia desconocida falla: aprobarlo a ciegas dejaría pasar justo el caso que se quiere detectar.
- El constructor y cada revisor son de familias distintas, y los dos revisores también entre sí.

En modo `--plantilla` (el workflow de SF-GF, con marcadores) se exige que los marcadores sean
distintos por rol.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import yaml

# Prefijo del ID de modelo (en minúsculas) → familia. Se ordena por prefijo más largo al comparar.
FAMILIAS_POR_DEFECTO: dict[str, str] = {
    "claude": "anthropic",
    "gpt": "openai",
    "o3": "openai",
    "o4": "openai",
    "gemini": "google",
    "gemma": "google",
    "glm": "zhipu",
    "minimax": "minimax",
    "deepseek": "deepseek",
    "qwen": "alibaba",
    "kimi": "moonshot",
    "mistral": "mistral",
    "llama": "meta",
    "grok": "xai",
}
WORKFLOW_POR_DEFECTO = ".kiro/workflows/sf-gf-feature-delivery.workflow.yaml"
_MARCADOR = re.compile(r"^MODEL_[A-Z_]+$")
_CONSTRUCTOR = "wf-coder"
_REVISOR = "semantic_reviewer"


def familia_de(modelo: str, familias: dict[str, str]) -> str | None:
    """Familia de un ID de modelo por el prefijo más largo que coincida, o `None`."""
    ident = modelo.strip().lower()
    for prefijo in sorted(familias, key=len, reverse=True):
        if ident.startswith(prefijo.lower()):
            return familias[prefijo]
    return None


def _aplanar(pasos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    salida: list[dict[str, Any]] = []
    for paso in pasos:
        salida.append(paso)
        salida += _aplanar(paso.get("steps") or [])
        salida += _aplanar(paso.get("branches") or [])
    return salida


def verificar(
    workflow: dict[str, Any], familias: dict[str, str], *, plantilla: bool = False
) -> list[str]:
    """Devuelve la lista de errores; vacía si el workflow cumple la diversidad de modelos."""
    errores: list[str] = []
    constructores: list[tuple[str, str]] = []  # (id del paso, clave de comparación)
    revisores: list[tuple[str, str]] = []

    for paso in _aplanar(workflow.get("steps") or []):
        agente = paso.get("agent")
        if agente not in {_CONSTRUCTOR, _REVISOR}:
            continue
        id_ = str(paso.get("id", "?"))
        modelo = paso.get("modelId")
        if not modelo:
            errores.append(
                f"{id_}: no fija modelId; Kiro usaría el modelo de la sesión que lanza la corrida"
            )
            continue
        modelo = str(modelo)
        if plantilla:
            clave = modelo
            if not _MARCADOR.match(modelo):
                errores.append(f"{id_}: en la plantilla el modelId debe ser un marcador MODEL_*")
        elif _MARCADOR.match(modelo):
            errores.append(
                f"{id_}: modelId {modelo!r} es un marcador de la plantilla: reemplazá por el ID "
                "real que muestra `/model`"
            )
            continue
        else:
            familia = familia_de(modelo, familias)
            if familia is None:
                errores.append(
                    f"{id_}: no se conoce la familia de {modelo!r}; agregala con --familias "
                    "(prefijo: familia)"
                )
                continue
            clave = familia
        (constructores if agente == _CONSTRUCTOR else revisores).append((id_, clave))

    claves_constructor = {clave for _, clave in constructores}
    vistos: dict[str, str] = {}
    for id_, clave in revisores:
        if clave in claves_constructor:
            errores.append(
                f"{id_}: el revisor es de la misma familia ({clave}) que el constructor; "
                "debe ser de otra"
            )
        elif clave in vistos:
            errores.append(
                f"{id_}: los dos revisores son de la misma familia ({clave}) "
                f"(también {vistos[clave]}); deben ser de familias distintas entre sí"
            )
        vistos.setdefault(clave, id_)
    return errores


def _cargar_familias(ruta: Path | None) -> dict[str, str]:
    familias = dict(FAMILIAS_POR_DEFECTO)
    if ruta is not None:
        extra = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
        if not isinstance(extra, dict):
            raise ValueError(f"{ruta}: se espera un mapa prefijo: familia")
        familias.update({str(k): str(v) for k, v in extra.items()})
    return familias


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0] if __doc__ else None)
    parser.add_argument("--workflow", type=Path, default=Path(WORKFLOW_POR_DEFECTO))
    parser.add_argument("--familias", type=Path, help="YAML prefijo: familia que amplía la tabla")
    parser.add_argument(
        "--plantilla", action="store_true", help="el workflow tiene marcadores MODEL_*"
    )
    args = parser.parse_args()
    if not args.workflow.is_file():
        print(f"error: no existe el workflow {args.workflow}", file=sys.stderr)
        return 2
    try:
        familias = _cargar_familias(args.familias)
        workflow = yaml.safe_load(args.workflow.read_text(encoding="utf-8"))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not isinstance(workflow, dict):
        print(f"error: {args.workflow} no es un workflow válido", file=sys.stderr)
        return 2
    errores = verificar(workflow, familias, plantilla=args.plantilla)
    if errores:
        print("Diversidad de modelos incumplida:\n- " + "\n- ".join(errores), file=sys.stderr)
        return 1
    print("[workflow] constructor y revisores son de familias distintas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
