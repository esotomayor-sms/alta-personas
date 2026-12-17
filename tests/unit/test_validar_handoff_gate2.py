"""Spec: SF-GF | Req: handoff Gate 2 con revisión interna pendiente."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from ruamel.yaml import YAML

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.sfgf import set_status, validar_handoff_gate2


def _write_yaml(path: Path, data: dict[str, object]) -> None:
    yaml = YAML()
    with path.open("w", encoding="utf-8") as stream:
        yaml.dump(data, stream)


def _exception() -> dict[str, object]:
    return {
        "authorized": True,
        "decision": "Iniciar Gate 2",
        "authorized_by": "Persona autorizada",
        "authorized_at": "2026-12-12T00:00:00Z",
        "reason": "Autorización explícita",
        "risk_acknowledgement": "Gate 2 conserva independencia",
    }


def _finding(*, severity: str = "HIGH", ident: str = "CR-01") -> dict[str, str]:
    return {
        "id": ident,
        "origin": "internal-review",
        "severity": severity,
        "evidence": f".kiro/specs/spec/internal-code-review.json#{ident}",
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


def _preparar_revise(spec: Path, findings: list[dict[str, object]]) -> None:
    spec.mkdir()
    (spec / "internal-code-review.json").write_text(
        json.dumps({"verdict": "REVISE", "findings": findings}), encoding="utf-8"
    )
    _write_yaml(
        spec / "implementation-findings.yaml",
        {
            "feature_id": "FEAT-999",
            "gate2_exception": _exception(),
            "findings": [
                _finding(severity=str(finding["severity"]), ident=str(finding["id"]))
                for finding in findings
            ],
        },
    )


def test_revise_requires_one_to_one_authorized_exception(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = tmp_path / "spec"
    _preparar_revise(spec, [{"id": "CR-01", "severity": "HIGH", "status": "confirmed"}])
    monkeypatch.setattr(validar_handoff_gate2, "find_spec", lambda _: spec)

    assert "REVISE autorizado" in validar_handoff_gate2.validar("FEAT-999")


def test_revise_rejects_unauthorized_missing_or_malformed_entries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = tmp_path / "spec"
    _preparar_revise(spec, [{"id": "CR-01", "severity": "HIGH", "status": "confirmed"}])
    registro = validar_handoff_gate2.load_yaml(spec / "implementation-findings.yaml")
    registro["gate2_exception"]["authorized"] = False
    _write_yaml(spec / "implementation-findings.yaml", registro)
    monkeypatch.setattr(validar_handoff_gate2, "find_spec", lambda _: spec)

    with pytest.raises(validar_handoff_gate2.HandoffError, match="authorized"):
        validar_handoff_gate2.validar("FEAT-999")

    registro["gate2_exception"]["authorized"] = True
    registro["findings"] = []
    _write_yaml(spec / "implementation-findings.yaml", registro)
    with pytest.raises(validar_handoff_gate2.HandoffError, match="falta el finding abierto"):
        validar_handoff_gate2.validar("FEAT-999")

    registro["findings"] = [_finding()]
    registro["findings"][0].pop("risk")
    _write_yaml(spec / "implementation-findings.yaml", registro)
    with pytest.raises(validar_handoff_gate2.HandoffError, match="falta `risk`"):
        validar_handoff_gate2.validar("FEAT-999")


@pytest.mark.parametrize(
    ("alter", "message"),
    [
        (lambda registro: registro["findings"].append(dict(registro["findings"][0])), "duplicado"),
        (lambda registro: registro["findings"][0].update(severity="LOW"), "no coincide"),
        (lambda registro: registro["findings"][0].update(origin="gate2"), "origen"),
    ],
)
def test_revise_rejects_duplicate_or_mismatched_entries(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    alter: object,
    message: str,
) -> None:
    spec = tmp_path / "spec"
    _preparar_revise(spec, [{"id": "CR-01", "severity": "HIGH", "status": "confirmed"}])
    registro = validar_handoff_gate2.load_yaml(spec / "implementation-findings.yaml")
    assert callable(alter)
    alter(registro)
    _write_yaml(spec / "implementation-findings.yaml", registro)
    monkeypatch.setattr(validar_handoff_gate2, "find_spec", lambda _: spec)

    with pytest.raises(validar_handoff_gate2.HandoffError, match=message):
        validar_handoff_gate2.validar("FEAT-999")


def test_revise_allows_retained_closed_finding_with_closure_disposition(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = tmp_path / "spec"
    _preparar_revise(
        spec,
        [
            {"id": "CR-01", "severity": "HIGH", "status": "confirmed"},
            {"id": "CR-02", "severity": "MEDIUM", "status": "resolved"},
        ],
    )
    registro = validar_handoff_gate2.load_yaml(spec / "implementation-findings.yaml")
    registro["findings"][1]["disposition"] = "CORREGIDO"
    _write_yaml(spec / "implementation-findings.yaml", registro)
    monkeypatch.setattr(validar_handoff_gate2, "find_spec", lambda _: spec)

    assert "REVISE autorizado" in validar_handoff_gate2.validar("FEAT-999")

    registro["findings"][1]["disposition"] = "DIFERIDO"
    _write_yaml(spec / "implementation-findings.yaml", registro)
    with pytest.raises(validar_handoff_gate2.HandoffError, match="cerrado"):
        validar_handoff_gate2.validar("FEAT-999")


def test_critical_cannot_use_handoff_exception(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = tmp_path / "spec"
    _preparar_revise(spec, [{"id": "CR-01", "severity": "CRITICAL", "status": "confirmed"}])
    monkeypatch.setattr(validar_handoff_gate2, "find_spec", lambda _: spec)

    with pytest.raises(validar_handoff_gate2.HandoffError, match="CRITICAL"):
        validar_handoff_gate2.validar("FEAT-999")


def test_approved_review_is_normal_handoff(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    spec = tmp_path / "spec"
    spec.mkdir()
    (spec / "internal-code-review.json").write_text('{"verdict": "APPROVED"}', encoding="utf-8")
    monkeypatch.setattr(validar_handoff_gate2, "find_spec", lambda _: spec)

    assert validar_handoff_gate2.validar("FEAT-999") == "revisión interna APPROVED"


def test_status_transition_enforces_handoff_validator(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = tmp_path / "spec"
    spec.mkdir()
    meta_path = spec / "feature-meta.yaml"
    _write_yaml(
        meta_path,
        {
            "lifecycle": {
                "status": "AGENT_BUILDING",
                "requirements_sha256": "freeze",
                "gate_1_spec_signoff": {"client_approved": True, "architect_approved": True},
            }
        },
    )
    monkeypatch.setattr(set_status, "find_spec", lambda _: spec)
    monkeypatch.setattr(
        set_status,
        "validar_handoff_gate2",
        lambda _: (_ for _ in ()).throw(set_status.HandoffError("sin excepción")),
    )
    monkeypatch.setattr(
        sys, "argv", ["set_status", "--feature", "FEAT-999", "--to", "INDEPENDENT_VALIDATION"]
    )

    assert set_status.main() == 1
    assert set_status.load_yaml(meta_path)["lifecycle"]["status"] == "AGENT_BUILDING"
