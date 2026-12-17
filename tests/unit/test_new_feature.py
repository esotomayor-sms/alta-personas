"""Spec: SF-GF | Req: toda Feature inicia con registro de findings."""

from __future__ import annotations

import sys
from pathlib import Path

from ruamel.yaml import YAML

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.sfgf import new_feature


def test_new_feature_creates_unauthorized_findings_registry(
    tmp_path: Path, monkeypatch: object
) -> None:
    template_dir = tmp_path / ".kiro" / "spec-templates"
    template_dir.mkdir(parents=True)
    template_dir.joinpath("implementation-findings.template.yaml").write_text(
        "feature_id: FEAT-XXX\ngate2_exception:\n  authorized: false\nfindings:\n"
        "  - evidence: .kiro/specs/FEAT-XXX-slug/internal-code-review.json#CR-01\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(new_feature, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "new_feature",
            "--feature",
            "FEAT-123",
            "--slug",
            "registro",
            "--title",
            "Registro",
            "--domain",
            "personas",
        ],
    )

    assert new_feature.main() == 0

    registry = tmp_path / ".kiro" / "specs" / "FEAT-123-registro" / "implementation-findings.yaml"
    data = YAML(typ="safe").load(registry.read_text(encoding="utf-8"))
    assert data["feature_id"] == "FEAT-123"
    assert data["gate2_exception"]["authorized"] is False
    assert data["findings"][0]["evidence"] == (
        ".kiro/specs/FEAT-123-registro/internal-code-review.json#CR-01"
    )
