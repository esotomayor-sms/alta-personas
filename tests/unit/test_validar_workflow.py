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


def test_rejects_loop_that_continues_when_iterations_are_exhausted() -> None:
    recipe = copy.deepcopy(_recipe())
    _find(recipe["steps"], "tdd-implementation-and-review-loop")["onMaxIterations"] = "continue"

    result = validar(recipe, _ROOT)

    assert any("onMaxIterations: pause" in error for error in result.errores)


def test_rejects_parallel_review_without_prior_archive_or_manual_report_validation() -> None:
    recipe = copy.deepcopy(_recipe())
    tdd = _find(recipe["steps"], "tdd-implementation-and-review-loop")
    tdd["steps"] = [step for step in tdd["steps"] if step["id"] != "archive-before-internal-review"]
    _find(recipe["steps"], "dual-model-internal-reviews")["joinPolicy"] = "any"
    _find(recipe["steps"], "review-logic-and-tdd")["prompt"] = "Escribí el informe."
    _find(recipe["steps"], "aggregate-internal-reviews")["prompt"] = "Consolidá lo disponible."

    result = validar(recipe, _ROOT)

    assert any("archive-before-internal-review" in error for error in result.errores)
    assert any("joinPolicy debe ser all" in error for error in result.errores)
    assert any("validar su informe manual" in error for error in result.errores)
    assert any("debe validar ambos informes" in error for error in result.errores)


def test_rejects_handoff_barrier_that_does_not_require_approved_internal_review() -> None:
    recipe = copy.deepcopy(_recipe())
    loop = _find(recipe["steps"], "tdd-implementation-and-review-loop")
    loop["stopCondition"]["fileCheck"]["value"] = "REVISE"

    result = validar(recipe, _ROOT)

    assert any("APPROVED solo habilita el handoff" in error for error in result.errores)
