"""Spec: SF-GF | Req: historial inmutable de resultados Gate 2."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import pytest
from ruamel.yaml import YAML

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.sfgf import gate2_registro, registrar_gate2
from scripts.sfgf.gate2_registro import RegistroError


def _write_yaml(path: Path, data: dict[str, object]) -> None:
    yaml = YAML()
    with path.open("w", encoding="utf-8") as stream:
        yaml.dump(data, stream)


def _report(directory: Path, commit: str, *, verdict: str = "REJECTED") -> Path:
    directory.mkdir(parents=True)
    report = directory / "validation-report.json"
    report.write_text(
        json.dumps(
            {
                "schema_version": "1.2",
                "feature_id": "FEAT-999",
                "evaluated_commit": commit,
                "timestamp": "2026-12-12T00:00:00Z",
                "mode": "full",
                "verdict": verdict,
                "gatekeeper_version": "test",
            }
        ),
        encoding="utf-8",
    )
    attachment = directory / "attachments" / "evidence.txt"
    attachment.parent.mkdir()
    attachment.write_text("evidence", encoding="utf-8")
    return report


def _prepare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    spec = tmp_path / ".kiro" / "specs" / "FEAT-999-registro"
    spec.mkdir(parents=True)
    meta_path = spec / "feature-meta.yaml"
    _write_yaml(
        meta_path,
        {
            "feature_id": "FEAT-999",
            "lifecycle": {
                "status": "INDEPENDENT_VALIDATION",
                "gate_2_antigravity_validation": {
                    "verdict": "PENDING",
                    "attempts": 0,
                    "last_evaluated_commit": "",
                    "last_report_path": "",
                },
            },
        },
    )
    monkeypatch.setattr(registrar_gate2, "find_spec", lambda _: spec)
    monkeypatch.setattr(registrar_gate2, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(registrar_gate2, "exigir_codigo_evaluado", lambda *_: None)
    return spec, meta_path


def _args(report: Path) -> argparse.Namespace:
    return argparse.Namespace(feature="FEAT-999", reporte=str(report), run=None, max_attempts=3)


def test_registrar_archives_each_attempt_and_optional_attachments(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec, meta_path = _prepare(tmp_path, monkeypatch)
    commits = ["a" * 40, "b" * 40, "c" * 40]

    for attempt, commit in enumerate(commits, start=1):
        registrar_gate2._registrar(_args(_report(tmp_path / f"report-{attempt}", commit)), spec)

    history = spec / "gate2-history"
    for attempt, commit in enumerate(commits, start=1):
        archived = history / f"attempt-{attempt:03d}-{commit}"
        assert (archived / "validation-report.json").is_file()
        assert (archived / "attachments" / "evidence.txt").read_text(encoding="utf-8") == "evidence"
    block = registrar_gate2.load_yaml(meta_path)["lifecycle"]["gate_2_antigravity_validation"]
    assert block["attempts"] == 3
    assert block["last_report_path"].endswith(f"attempt-003-{commits[-1]}/validation-report.json")
    assert registrar_gate2.load_yaml(meta_path)["lifecycle"]["status"] == "BLOCKED"


def test_registrar_rejects_duplicate_commit_and_existing_archive_before_mutation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec, meta_path = _prepare(tmp_path, monkeypatch)
    commit = "d" * 40
    report = _report(tmp_path / "report", commit)
    registrar_gate2._registrar(_args(report), spec)

    with pytest.raises(RegistroError, match="ya está registrado"):
        registrar_gate2._registrar(_args(report), spec)

    duplicate_spec, duplicate_meta = _prepare(tmp_path / "other", monkeypatch)
    existing = duplicate_spec / "gate2-history" / f"attempt-001-{commit}"
    existing.mkdir(parents=True)
    sentinel = existing / "validation-report.json"
    sentinel.write_text("preserve", encoding="utf-8")
    before = duplicate_meta.read_text(encoding="utf-8")

    with pytest.raises(RegistroError, match="no se sobrescribe"):
        registrar_gate2._registrar(_args(report), duplicate_spec)

    assert duplicate_meta.read_text(encoding="utf-8") == before
    assert sentinel.read_text(encoding="utf-8") == "preserve"


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, capture_output=True, check=True, text=True)


def test_exigir_codigo_evaluado_allows_gate2_history_with_real_git(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "test@example.invalid")
    _git(tmp_path, "config", "user.name", "Test User")
    spec = tmp_path / ".kiro" / "specs" / "FEAT-999-registro"
    spec.mkdir(parents=True)
    _write_yaml(spec / "feature-meta.yaml", {"feature_id": "FEAT-999"})
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-qm", "test: baseline")
    evaluated = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=tmp_path, text=True
    ).strip()
    history = spec / "gate2-history" / f"attempt-001-{evaluated}"
    history.mkdir(parents=True)
    (history / "validation-report.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(gate2_registro, "repo_root", lambda: tmp_path)

    gate2_registro.exigir_codigo_evaluado(evaluated, spec, "FEAT-999")


def test_registrar_allows_untracked_task_artifact_with_real_git(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "test@example.invalid")
    _git(tmp_path, "config", "user.name", "Test User")
    spec = tmp_path / ".kiro" / "specs" / "FEAT-999-registro"
    spec.mkdir(parents=True)
    _write_yaml(
        spec / "feature-meta.yaml",
        {
            "feature_id": "FEAT-999",
            "lifecycle": {
                "status": "INDEPENDENT_VALIDATION",
                "gate_2_antigravity_validation": {
                    "verdict": "PENDING",
                    "attempts": 0,
                    "last_evaluated_commit": "",
                    "last_report_path": "",
                },
            },
        },
    )
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-qm", "test: baseline")
    evaluated = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=tmp_path, text=True
    ).strip()
    task = tmp_path / ".agents" / "tasks" / "investigation.md"
    task.parent.mkdir(parents=True)
    task.write_text("preserve", encoding="utf-8")
    report = _report(tmp_path / "report", evaluated)
    monkeypatch.setattr(gate2_registro, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(registrar_gate2, "repo_root", lambda: tmp_path)

    registrar_gate2._registrar(_args(report), spec)

    assert task.read_text(encoding="utf-8") == "preserve"
    assert (
        spec / "gate2-history" / f"attempt-001-{evaluated}" / "validation-report.json"
    ).is_file()


def test_registrar_archives_only_known_report_files_and_attachments(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec, _ = _prepare(tmp_path, monkeypatch)
    commit = "f" * 40
    report = _report(tmp_path / "report", commit)
    (report.parent / "validation-report.md").write_text("summary", encoding="utf-8")
    (report.parent / "reporte_qa.md").write_text("qa", encoding="utf-8")
    (report.parent / "unrelated-local-file.txt").write_text("do not archive", encoding="utf-8")

    registrar_gate2._registrar(_args(report), spec)

    archive = spec / "gate2-history" / f"attempt-001-{commit}"
    assert (archive / "validation-report.json").is_file()
    assert (archive / "validation-report.md").read_text(encoding="utf-8") == "summary"
    assert (archive / "reporte_qa.md").read_text(encoding="utf-8") == "qa"
    assert (archive / "attachments" / "evidence.txt").is_file()
    assert not (archive / "unrelated-local-file.txt").exists()


@pytest.mark.parametrize("kind", ["file", "directory"])
def test_registrar_rejects_symlinks_in_attachments(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    spec, meta_path = _prepare(tmp_path, monkeypatch)
    commit = "1" * 40
    report = _report(tmp_path / "report", commit)
    attachments = report.parent / "attachments"
    if kind == "file":
        external = tmp_path / "external.txt"
        external.write_text("outside", encoding="utf-8")
        (attachments / "linked.txt").symlink_to(external)
    else:
        external = tmp_path / "external"
        external.mkdir()
        (external / "outside.txt").write_text("outside", encoding="utf-8")
        (attachments / "linked").symlink_to(external, target_is_directory=True)

    before = meta_path.read_text(encoding="utf-8")
    with pytest.raises(RegistroError, match="enlace simbólico"):
        registrar_gate2._registrar(_args(report), spec)

    assert meta_path.read_text(encoding="utf-8") == before
    assert not (spec / "gate2-history" / f"attempt-001-{commit}").exists()


def test_registrar_approved_result_waits_for_ci_verification(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec, meta_path = _prepare(tmp_path, monkeypatch)

    registrar_gate2._registrar(
        _args(_report(tmp_path / "approved", "e" * 40, verdict="APPROVED")), spec
    )

    assert registrar_gate2.load_yaml(meta_path)["lifecycle"]["status"] == "INDEPENDENT_VALIDATION"
