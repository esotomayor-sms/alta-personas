"""Spec: SF-GF | Req: evidencia de revisión interna por iteración."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.sfgf import archive_workflow_artifacts


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    spec = tmp_path / ".kiro" / "specs" / "FEAT-999-prueba"
    spec.mkdir(parents=True)
    (spec / "feature-meta.yaml").write_text("lifecycle:\n  spec_version: 2.3.4\n", encoding="utf-8")
    monkeypatch.setattr(archive_workflow_artifacts, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(archive_workflow_artifacts, "find_spec", lambda _: spec)
    return tmp_path, spec


def _canonical(workspace: Path, spec: Path, *, body: str = "evidencia") -> None:
    runs = workspace / ".kiro" / "workflow-runs"
    runs.mkdir(parents=True, exist_ok=True)
    (spec / "internal-code-review.json").write_text(body, encoding="utf-8")
    (runs / "FEAT-999-review-a.md").write_text(body, encoding="utf-8")
    (runs / "FEAT-999-review-b.md").write_text(body, encoding="utf-8")


def test_first_run_is_a_noop(workspace: tuple[Path, Path]) -> None:
    root, _ = workspace

    assert archive_workflow_artifacts.archivar("FEAT-999", "setup") == []
    assert not (root / ".kiro" / "workflow-runs" / "_archive").exists()


def test_setup_archives_stale_reports_with_collision_safe_versioned_destinations(
    workspace: tuple[Path, Path],
) -> None:
    root, spec = workspace
    runs = root / ".kiro" / "workflow-runs"
    (spec / "design-review.json").write_text("design-1", encoding="utf-8")
    _canonical(root, spec, body="first")

    first = archive_workflow_artifacts.archivar("FEAT-999", "setup")
    assert {path.name for path in first} == {
        "design-review.json",
        "internal-code-review.json",
        "FEAT-999-review-a.md",
        "FEAT-999-review-b.md",
    }
    assert all("FEAT-999/2.3.4/setup" in str(path) for path in first)
    assert not (spec / "design-review.json").exists()
    assert not (spec / "internal-code-review.json").exists()
    assert not (runs / "FEAT-999-review-a.md").exists()

    (spec / "design-review.json").write_text("design-2", encoding="utf-8")
    second = archive_workflow_artifacts.archivar("FEAT-999", "setup")
    assert second[0].name == "design-review.json.1"
    assert second[0].read_text(encoding="utf-8") == "design-2"
    assert first[0].read_text(encoding="utf-8") == "design-1"


def test_before_review_snapshots_each_iteration_and_resets_canonical_reports(
    workspace: tuple[Path, Path],
) -> None:
    root, spec = workspace
    runs = root / ".kiro" / "workflow-runs"
    _canonical(root, spec, body="iteration one")

    first = archive_workflow_artifacts.archivar("FEAT-999", "before-review")
    assert {path.parent.name for path in first} == {"iteration-001"}
    assert all("FEAT-999/2.3.4/iteration-001" in str(path) for path in first)
    assert not (spec / "internal-code-review.json").exists()
    assert not (runs / "FEAT-999-review-a.md").exists()
    assert not (runs / "FEAT-999-review-b.md").exists()

    _canonical(root, spec, body="iteration two")
    second = archive_workflow_artifacts.archivar("FEAT-999", "before-review")
    assert {path.parent.name for path in second} == {"iteration-002"}
    assert all(path.read_text(encoding="utf-8") == "iteration two" for path in second)


def test_never_touches_unrelated_task_artifacts(workspace: tuple[Path, Path]) -> None:
    root, spec = workspace
    task_artifact = root / ".agents" / "tasks" / "evidence.json"
    task_artifact.parent.mkdir(parents=True)
    task_artifact.write_text("preserve", encoding="utf-8")
    _canonical(root, spec)

    archive_workflow_artifacts.archivar("FEAT-999", "before-review")

    assert task_artifact.read_text(encoding="utf-8") == "preserve"


def test_rejects_symlinked_canonical_report_without_following_it(
    workspace: tuple[Path, Path],
) -> None:
    root, spec = workspace
    external = root / "outside.json"
    external.write_text("preserve", encoding="utf-8")
    report = spec / "internal-code-review.json"
    report.symlink_to(external)

    with pytest.raises(archive_workflow_artifacts.ArchiveError, match="enlace simbólico"):
        archive_workflow_artifacts.archivar("FEAT-999", "before-review")

    assert external.read_text(encoding="utf-8") == "preserve"
    assert report.is_symlink()


def test_rejects_spec_outside_the_repository(
    workspace: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, _ = workspace
    external = root.parent / "external-spec"
    external.mkdir()
    (external / "feature-meta.yaml").write_text(
        "lifecycle:\n  spec_version: 2.3.4\n", encoding="utf-8"
    )
    monkeypatch.setattr(archive_workflow_artifacts, "find_spec", lambda _: external)

    with pytest.raises(archive_workflow_artifacts.ArchiveError, match="fuera del repositorio"):
        archive_workflow_artifacts.archivar("FEAT-999", "setup")
