"""Spec: SF-GF | Req: handoff Gate 2 con revisión interna pendiente."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from ruamel.yaml import YAML

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.sfgf import validar_handoff_gate2


def _write_yaml(path: Path, data: dict[str, object]) -> None:
    yaml = YAML()
    with path.open("w", encoding="utf-8") as stream:
        yaml.dump(data, stream)


def _finding(*, severity: str = "HIGH") -> dict[str, str]:
    return {
        "id": "CR-01",
        "origin": "internal-review",
        "severity": severity,
        "evidence": "internal-code-review.json#CR-01",
        "affected_requirement": "REQ-01.5",
        "disposition": "DIFERIDO",
        "decision": "Decisión humana",
        "authorized_by": "Persona autorizada",
        "reason": "Validación independiente",
        "risk": "Riesgo conocido",
        "user_impact": "Pendiente de Gate 2",
        "owner": "Responsable de Feature",
        "destination": "Gate 2",
        "recorded_at": "2026-12-12T00:00:00Z",
        "closure_criterion": "Prueba de corrección",
    }


def test_revise_requires_authorized_exception(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "internal-code-review.json").write_text(
        json.dumps({"verdict": "REVISE", "findings": [{"id": "CR-01"}]}), encoding="utf-8"
    )
    _write_yaml(
        spec / "implementation-findings.yaml",
        {
            "gate2_exception": {
                "authorized": True,
                "decision": "Iniciar Gate 2",
                "authorized_by": "Persona autorizada",
                "authorized_at": "2026-12-12T00:00:00Z",
                "reason": "Autorización explícita",
                "risk_acknowledgement": "Gate 2 conserva independencia",
            },
            "findings": [_finding()],
        },
    )
    monkeypatch.setattr(validar_handoff_gate2, "find_spec", lambda _: spec)

    assert "REVISE autorizado" in validar_handoff_gate2.validar("FEAT-999")


def test_critical_cannot_use_handoff_exception(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "internal-code-review.json").write_text(
        json.dumps({"verdict": "REVISE", "findings": [{"id": "CR-01"}]}), encoding="utf-8"
    )
    _write_yaml(
        spec / "implementation-findings.yaml",
        {
            "gate2_exception": {
                "authorized": True,
                "decision": "Iniciar Gate 2",
                "authorized_by": "Persona autorizada",
                "authorized_at": "2026-12-12T00:00:00Z",
                "reason": "Autorización explícita",
                "risk_acknowledgement": "Riesgo aceptado",
            },
            "findings": [_finding(severity="CRITICAL")],
        },
    )
    monkeypatch.setattr(validar_handoff_gate2, "find_spec", lambda _: spec)

    with pytest.raises(validar_handoff_gate2.HandoffError, match="CRITICAL"):
        validar_handoff_gate2.validar("FEAT-999")
