"""Spec: SF-GF | Req: mapa generado de ejecución en Kiro."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.sfgf import gen_feature_map


def _meta() -> dict[str, object]:
    return {
        "feature_id": "FEAT-999",
        "slug": "prueba",
        "product_wave": 0,
        "sizing": {"t_shirt": "XS", "spec_points": 1},
        "lifecycle": {
            "status": "SPEC_APPROVED",
            "gate_1_spec_signoff": {
                "client_approved": True,
                "architect_approved": True,
            },
            "gate_2_antigravity_validation": {"verdict": "PENDING", "attempts": 0},
            "gate_3_client_uat": {"accepted": False},
        },
        "dependencies": [],
    }


def test_check_accepts_deterministic_generated_map(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec = tmp_path / ".kiro" / "specs" / "FEAT-999-prueba"
    spec.mkdir(parents=True)
    (spec / "feature-meta.yaml").write_text(
        """
feature_id: FEAT-999
slug: prueba
product_wave: 0
sizing:
  t_shirt: XS
  spec_points: 1
lifecycle:
  status: SPEC_APPROVED
  gate_1_spec_signoff:
    client_approved: true
    architect_approved: true
  gate_2_antigravity_validation:
    verdict: PENDING
    attempts: 0
  gate_3_client_uat:
    accepted: false
dependencies: []
""".lstrip(),
        encoding="utf-8",
    )
    monkeypatch.setattr(gen_feature_map, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(gen_feature_map, "spec_dirs", lambda: [spec])
    expected = gen_feature_map._contenido()
    target = tmp_path / ".kiro" / "specs" / "_feature-map.md"
    target.write_text(expected, encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["gen_feature_map", "--check"])

    assert gen_feature_map.main() == 0
    assert gen_feature_map._contenido() == expected
