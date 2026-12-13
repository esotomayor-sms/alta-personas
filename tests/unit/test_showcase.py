# Spec: FEAT-000 | Req: REQ-01.1 | Property: PROP-01
from scripts.showcase.guion import PASOS


def test_guion_cubre_requisitos_congelados() -> None:
    requisitos = {req for paso in PASOS for req in paso.clausulas}
    assert requisitos == {f"FEAT-000:REQ-01.{n}" for n in range(1, 5)}


def test_gate_workflow_is_ci_only() -> None:
    workflow = open(".github/workflows/gate.yml").read()
    assert "pull_request:" in workflow
    assert "github.event.pull_request.head.sha" in workflow
    assert "sfgf-gatekeeper run" in workflow
    assert "actions/upload-artifact@v4" in workflow
    assert "verificar_gate2" in workflow
