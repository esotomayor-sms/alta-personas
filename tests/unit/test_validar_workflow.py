"""Spec: SF-GF | Req: receta de entrega falla cerrada al perder barreras."""

from __future__ import annotations

import copy
import sys
from pathlib import Path
from typing import Any

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.sfgf.validar_workflow import validar

_ROOT = Path(__file__).resolve().parents[2]
_WORKFLOW = _ROOT / ".kiro" / "workflows" / "sf-gf-feature-delivery.workflow.yaml"


def _recipe() -> dict[str, Any]:
    return yaml.safe_load(_WORKFLOW.read_text(encoding="utf-8"))


def _find(nodes: list[dict[str, Any]], ident: str) -> dict[str, Any]:
    for node in nodes:
        if node.get("id") == ident:
            return node
        for key in ("steps", "branches"):
            children = node.get(key)
            if isinstance(children, list):
                try:
                    return _find(children, ident)
                except LookupError:
                    pass
    raise LookupError(ident)


def test_real_delivery_recipe_keeps_the_required_fail_closed_barriers() -> None:
    result = validar(_recipe(), _ROOT)

    assert result.errores == []
    assert all("fileCheck.path" in warning for warning in result.avisos)
    assert len(result.avisos) == 2
