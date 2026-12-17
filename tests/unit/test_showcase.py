# Spec: FEAT-000 | Req: REQ-01.1 | Property: PROP-01
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from ruamel.yaml import YAML

from scripts.sfgf import gate2_registro, set_status
from scripts.sfgf.gate2_registro import RegistroError
from scripts.showcase import guion, planilla, registrar_aceptacion
from scripts.showcase.guion import PASOS


def _write_yaml(path: Path, data: dict[str, object]) -> None:
    yaml = YAML()
    with path.open("w", encoding="utf-8") as stream:
        yaml.dump(data, stream)


def _meta(status: str, gate2: dict[str, object]) -> dict[str, object]:
    return {
        "feature_id": "FEAT-000",
        "title": "Alta de persona",
        "lifecycle": {
            "status": status,
            "spec_version": "1.9.0",
            "requirements_sha256": "a" * 64,
            "gate_1_spec_signoff": {
                "client_approved": True,
                "architect_approved": True,
            },
            "gate_2_antigravity_validation": gate2,
            "gate_3_client_uat": {
                "accepted": False,
                "accepted_at": None,
                "receipt_ref": "",
                "receipt_sha256": "",
            },
        },
    }


def _prepare_spec(tmp_path: Path, *, approved: bool) -> tuple[Path, Path, dict[str, object]]:
    spec = tmp_path / ".kiro" / "specs" / "FEAT-000-persona-alta"
    spec.mkdir(parents=True)
    requirements = "\n".join(
        f"- **`REQ-01.{number}` (WHEN)**: cláusula {number}" for number in range(1, 5)
    )
    (spec / "requirements.md").write_text(requirements, encoding="utf-8")
    if approved:
        commit = "a" * 40
        report = spec / "gate2-history" / f"attempt-001-{commit}" / "validation-report.json"
        report.parent.mkdir(parents=True)
        report.write_text(
            json.dumps(
                {
                    "schema_version": "1.2",
                    "feature_id": "FEAT-000",
                    "evaluated_commit": commit,
                    "timestamp": "2026-12-12T00:00:00Z",
                    "mode": "full",
                    "verdict": "APPROVED",
                }
            ),
            encoding="utf-8",
        )
        gate2: dict[str, object] = {
            "verdict": "APPROVED",
            "attempts": 1,
            "last_evaluated_commit": commit,
            "last_report_path": report.relative_to(tmp_path).as_posix(),
        }
    else:
        gate2 = {
            "verdict": "PENDING",
            "attempts": 0,
            "last_evaluated_commit": "",
            "last_report_path": "",
        }
    meta_path = spec / "feature-meta.yaml"
    _write_yaml(meta_path, _meta("CLIENT_SHOWCASE", gate2))
    return spec, meta_path, gate2


def _registrar_args(*, rejected: bool = False) -> list[str]:
    args = [
        "registrar_aceptacion.py",
        "--feature",
        "FEAT-000",
        "--recibo-ref",
        "UAT-0001",
        "--recibo-sha256",
        "b" * 64,
    ]
    return [*args, "--rechazada"] if rejected else args


def test_guion_cubre_requisitos_congelados() -> None:
    requisitos = {req for paso in PASOS for req in paso.clausulas}
    assert requisitos == {f"FEAT-000:REQ-01.{n}" for n in range(1, 5)}


def test_guion_pausa_entre_pasos(monkeypatch: pytest.MonkeyPatch) -> None:
    confirmaciones: list[str] = []
    monkeypatch.setattr("builtins.input", lambda prompt: confirmaciones.append(prompt))

    assert guion.main(["--pausa"]) == 0

    assert len(confirmaciones) == len(PASOS) - 1


def test_guion_no_interactivo_omite_pausas(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "builtins.input", lambda prompt: pytest.fail("no debe esperar entrada interactiva")
    )

    assert guion.main(["--pausa", "--no-interactivo"]) == 0


def test_registrar_requiere_referencia_y_digest_no_sensibles(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "registrar_aceptacion.py",
            "--feature",
            "FEAT-000",
            "--recibo-ref",
            "nombre con espacios",
            "--recibo-sha256",
            "invalido",
        ],
    )

    assert registrar_aceptacion.main() == 1

    assert "identificador opaco" in capsys.readouterr().err


def test_planilla_rechaza_estado_sin_evidencia_gate2_y_no_escribe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    spec, _, _ = _prepare_spec(tmp_path, approved=False)
    monkeypatch.setattr(planilla, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(planilla, "spec_dirs", lambda: [spec])
    monkeypatch.setattr(gate2_registro, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(sys, "argv", ["planilla.py"])

    assert planilla.main() == 1

    assert "evidencia Gate 2 registrada y APPROVED" in capsys.readouterr().err
    assert not (tmp_path / "docs" / "showcase").exists()


def test_registrar_rechaza_evidencia_gate2_ausente_sin_mutar(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    spec, meta_path, _ = _prepare_spec(tmp_path, approved=False)
    before = meta_path.read_text(encoding="utf-8")
    monkeypatch.setattr(registrar_aceptacion, "find_spec", lambda _: spec)
    monkeypatch.setattr(gate2_registro, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(sys, "argv", _registrar_args())

    assert registrar_aceptacion.main() == 1

    assert "evidencia Gate 2 registrada y APPROVED" in capsys.readouterr().err
    assert meta_path.read_text(encoding="utf-8") == before


def test_registrar_guarda_solo_recibo_inmutable_y_redacta_salida(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    spec, meta_path, _ = _prepare_spec(tmp_path, approved=True)
    monkeypatch.setattr(registrar_aceptacion, "find_spec", lambda _: spec)
    monkeypatch.setattr(gate2_registro, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(gate2_registro, "exigir_codigo_evaluado", lambda *_: None)
    monkeypatch.setattr(gate2_registro, "verificacion_ci_gate2_exitosa", lambda *_: None)
    monkeypatch.setattr(sys, "argv", _registrar_args())

    assert registrar_aceptacion.main() == 0

    stored = YAML(typ="safe").load(meta_path.read_text(encoding="utf-8"))["lifecycle"][
        "gate_3_client_uat"
    ]
    assert stored["accepted"] is True
    assert stored["receipt_ref"] == "UAT-0001"
    assert stored["receipt_sha256"] == "b" * 64
    assert "accepted_by" not in stored
    output = capsys.readouterr().out
    assert "FEAT-000 aceptada; recibo registrado" in output
    assert "Cliente" not in output
    assert "Architect" not in output


def test_registrar_no_sobrescribe_recibo_ya_registrado(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    spec, meta_path, _ = _prepare_spec(tmp_path, approved=True)
    monkeypatch.setattr(registrar_aceptacion, "find_spec", lambda _: spec)
    monkeypatch.setattr(gate2_registro, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(gate2_registro, "exigir_codigo_evaluado", lambda *_: None)
    monkeypatch.setattr(gate2_registro, "verificacion_ci_gate2_exitosa", lambda *_: None)
    monkeypatch.setattr(sys, "argv", _registrar_args())
    assert registrar_aceptacion.main() == 0
    before = meta_path.read_text(encoding="utf-8")
    capsys.readouterr()
    monkeypatch.setattr(sys, "argv", _registrar_args(rejected=True))

    assert registrar_aceptacion.main() == 1

    assert "recibo UAT registrado e inmutable" in capsys.readouterr().err
    assert meta_path.read_text(encoding="utf-8") == before


def test_set_status_rechaza_client_showcase_sin_reporte_gate2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    spec, meta_path, gate2 = _prepare_spec(tmp_path, approved=False)
    _write_yaml(meta_path, _meta("INDEPENDENT_VALIDATION", gate2))
    before = meta_path.read_text(encoding="utf-8")
    monkeypatch.setattr(set_status, "find_spec", lambda _: spec)
    monkeypatch.setattr(gate2_registro, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(
        sys, "argv", ["set_status.py", "--feature", "FEAT-000", "--to", "CLIENT_SHOWCASE"]
    )

    assert set_status.main() == 1

    assert "CLIENT_SHOWCASE requiere Gate 2 registrado y APPROVED" in capsys.readouterr().err
    assert meta_path.read_text(encoding="utf-8") == before


def test_set_status_rechaza_reporte_fabricado_sin_atestacion_ci(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    spec, meta_path, gate2 = _prepare_spec(tmp_path, approved=True)
    _write_yaml(meta_path, _meta("INDEPENDENT_VALIDATION", gate2))
    before = meta_path.read_text(encoding="utf-8")
    monkeypatch.setattr(set_status, "find_spec", lambda _: spec)
    monkeypatch.setattr(gate2_registro, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(gate2_registro, "exigir_codigo_evaluado", lambda *_: None)
    monkeypatch.setattr(
        gate2_registro,
        "verificacion_ci_gate2_exitosa",
        lambda *_: (_ for _ in ()).throw(RegistroError("sin atestación CI")),
    )
    monkeypatch.setattr(
        sys, "argv", ["set_status.py", "--feature", "FEAT-000", "--to", "CLIENT_SHOWCASE"]
    )

    assert set_status.main() == 1

    assert "sin atestación CI" in capsys.readouterr().err
    assert meta_path.read_text(encoding="utf-8") == before


def test_planilla_rechaza_reporte_de_codigo_obsoleto(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    spec, _, _ = _prepare_spec(tmp_path, approved=True)
    monkeypatch.setattr(planilla, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(planilla, "spec_dirs", lambda: [spec])
    monkeypatch.setattr(gate2_registro, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(
        gate2_registro,
        "exigir_codigo_evaluado",
        lambda *_: (_ for _ in ()).throw(RegistroError("el reporte es de otro código")),
    )
    monkeypatch.setattr(sys, "argv", ["planilla.py"])

    assert planilla.main() == 1

    assert "el reporte es de otro código" in capsys.readouterr().err


def test_registrar_rechaza_verificacion_ci_fallida_sin_mutar(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    spec, meta_path, _ = _prepare_spec(tmp_path, approved=True)
    before = meta_path.read_text(encoding="utf-8")
    monkeypatch.setattr(registrar_aceptacion, "find_spec", lambda _: spec)
    monkeypatch.setattr(gate2_registro, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(gate2_registro, "exigir_codigo_evaluado", lambda *_: None)
    monkeypatch.setattr(
        gate2_registro,
        "verificacion_ci_gate2_exitosa",
        lambda *_: (_ for _ in ()).throw(RegistroError("la verificación CI falló")),
    )
    monkeypatch.setattr(sys, "argv", _registrar_args())

    assert registrar_aceptacion.main() == 1

    assert "la verificación CI falló" in capsys.readouterr().err
    assert meta_path.read_text(encoding="utf-8") == before


def test_uat_rechazada_vuelve_a_build_e_invalida_gate2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    spec, meta_path, gate2 = _prepare_spec(tmp_path, approved=True)
    meta = _meta("CLIENT_SHOWCASE", gate2)
    uat = meta["lifecycle"]["gate_3_client_uat"]
    assert isinstance(uat, dict)
    uat.update(
        accepted=False,
        accepted_at="2026-12-12T01:00:00Z",
        receipt_ref="UAT-0001",
        receipt_sha256="b" * 64,
    )
    _write_yaml(meta_path, meta)
    monkeypatch.setattr(set_status, "find_spec", lambda _: spec)
    monkeypatch.setattr(
        sys, "argv", ["set_status.py", "--feature", "FEAT-000", "--to", "AGENT_BUILDING"]
    )

    assert set_status.main() == 0

    lifecycle = YAML(typ="safe").load(meta_path.read_text(encoding="utf-8"))["lifecycle"]
    assert lifecycle["status"] == "AGENT_BUILDING"
    assert lifecycle["gate_2_antigravity_validation"]["verdict"] == "PENDING"
    assert lifecycle["gate_2_antigravity_validation"]["last_evaluated_commit"] == ""
    assert lifecycle["gate_3_client_uat"]["receipt_ref"] == ""
    assert lifecycle["gate_3_client_uat_history"] == [
        {
            "accepted": False,
            "accepted_at": "2026-12-12T01:00:00Z",
            "receipt_ref": "UAT-0001",
            "receipt_sha256": "b" * 64,
        }
    ]


def test_gate_workflow_is_ci_only() -> None:
    workflow = open(".github/workflows/gate.yml").read()
    assert "pull_request:" in workflow
    assert "github.event.pull_request.head.sha" in workflow
    assert "sfgf-gatekeeper run" in workflow
    assert "actions/upload-artifact@v4" in workflow
    assert "verificar_gate2" in workflow
