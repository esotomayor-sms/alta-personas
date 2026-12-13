# Spec: FEAT-000 | Req: REQ-01.1 | Property: PROP-01
import sys

import pytest

from scripts.showcase import guion, registrar_aceptacion
from scripts.showcase.guion import PASOS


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


@pytest.mark.parametrize(
    "clientes",
    [
        ["--cliente-it", "Ana IT"],
        ["--cliente-it", "Ana IT", "--cliente-it", "Beto IT", "--cliente-rrhh", "Rita RRHH"],
        ["--cliente-it", "Ana IT", "--cliente-rrhh", "Rita RRHH", "--cliente-rrhh", "Sara RRHH"],
    ],
)
def test_registrar_rechaza_aprobaciones_cliente_faltantes_o_duplicadas(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], clientes: list[str]
) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "registrar_aceptacion.py",
            "--feature",
            "FEAT-000",
            *clientes,
            "--arquitecto",
            "Arquitecto",
        ],
    )

    assert registrar_aceptacion.main() == 1

    assert "exactamente una aprobación" in capsys.readouterr().err


def test_gate_workflow_is_ci_only() -> None:
    workflow = open(".github/workflows/gate.yml").read()
    assert "pull_request:" in workflow
    assert "github.event.pull_request.head.sha" in workflow
    assert "sfgf-gatekeeper run" in workflow
    assert "actions/upload-artifact@v4" in workflow
    assert "verificar_gate2" in workflow
