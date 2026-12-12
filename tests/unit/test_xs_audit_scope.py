"""Spec: SF-GF XS audit policy | Req: audit-scope guard | Property: platform debt never blocks."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[2]))

from scripts.sfgf.xs_audit_scope import (
    AlcanceXSError,
    verificar_informe_kiro,
    verificar_reporte_gatekeeper,
)

_PASAJE_1 = "WHEN a valid request arrives, THE System SHALL return 201."
_PASAJE_2 = "WHEN a valid request arrives, THE System SHALL return 409."


def _spec_xs(tmp_path: Path) -> Path:
    spec = tmp_path / "FEAT-999-xs"
    spec.mkdir()
    (spec / "feature-meta.yaml").write_text("sizing:\n  t_shirt: XS\n", encoding="utf-8")
    (spec / "requirements.md").write_text(
        f"""- **`REQ-01.1` (Event-Driven)**: `{_PASAJE_1}`
- **`REQ-01.2` (Event-Driven)**: `{_PASAJE_2}`
""",
        encoding="utf-8",
    )
    (spec / "auditoria-xs-alcance.yaml").write_text(
        """clausulas_funcionales:
  - REQ-01.1
  - REQ-01.2
decisiones_aprobadas:
  - id: DEC-XS-01
    clausulas:
      - REQ-01.1
      - REQ-01.2
""",
        encoding="utf-8",
    )
    return spec


def _report(
    spec: Path,
    findings: str = "Sin hallazgos.",
    debts: str = "Sin deudas de plataforma.",
    result: str | None = None,
) -> bytes:
    scope = hashlib.sha256((spec / "auditoria-xs-alcance.yaml").read_bytes()).hexdigest()
    if result is None:
        result = "- **Bloqueantes abiertos:** `0`\n**Total: CRITICAL 0, HIGH 0, MEDIUM 0, LOW 0.**"
    return f"""## Declaración de alcance XS
- **Scope SHA-256**: `{scope}`

## Hallazgos
{findings}

## Deudas de plataforma
{debts}

## Resultado
{result}
""".encode()


def _pasajes_directos() -> str:
    return f"`REQ-01.1` = `{_PASAJE_1}` ↔ `REQ-01.2` = `{_PASAJE_2}`"


def _pasajes_gatekeeper() -> list[dict[str, str]]:
    return [
        {"requirement": "REQ-01.1", "passage": _PASAJE_1},
        {"requirement": "REQ-01.2", "passage": _PASAJE_2},
    ]


def test_admite_informe_final_sin_hallazgos(tmp_path: Path) -> None:
    spec = _spec_xs(tmp_path)

    verificar_informe_kiro(spec, _report(spec), bloqueantes=0)


def test_admite_deuda_de_plataforma_no_bloqueante(tmp_path: Path) -> None:
    spec = _spec_xs(tmp_path)
    findings = """- **severidad:** `MEDIUM`
  **ámbito:** `PLATAFORMA`
  **cláusulas afectadas:** `—`
  **decisión aprobada:** `—`
  **pasajes incompatibles:** `—`
  **qué dice el contrato:** La observación requiere una garantía transversal de despliegue.
  **recomendación para Spec Architect:** Registrar la deuda sin ampliar FEAT-999."""
    debts = """- **id:** `DEUDA-PLAT-01`
  **tema:** Despliegue
  **riesgo:** Falta decidir el control transversal.
  **origen:** Auditoría XS final.
  **siguiente destino:** Backlog de plataforma."""
    result = "- **Bloqueantes abiertos:** `0`\n**Total: CRITICAL 0, HIGH 0, MEDIUM 1, LOW 0.**"

    verificar_informe_kiro(spec, _report(spec, findings, debts, result), bloqueantes=0)


def test_rechaza_high_de_plataforma_y_conteo_que_intenta_bloquear(tmp_path: Path) -> None:
    spec = _spec_xs(tmp_path)
    findings = """- **severidad:** `HIGH`
  **ámbito:** `PLATAFORMA`
  **cláusulas afectadas:** `—`
  **decisión aprobada:** `—`
  **pasajes incompatibles:** `—`
  **qué dice el contrato:** La observación pide telemetría adicional.
  **recomendación para Spec Architect:** Registrar la deuda."""
    debts = """- **id:** `DEUDA-PLAT-01`
  **tema:** Telemetría
  **riesgo:** Falta una política transversal.
  **origen:** Auditoría XS final.
  **siguiente destino:** Backlog de plataforma."""
    result = "- **Bloqueantes abiertos:** `1`\n**Total: CRITICAL 0, HIGH 1, MEDIUM 0, LOW 0.**"

    with pytest.raises(AlcanceXSError, match="solo una CONTRADICCION_DIRECTA"):
        verificar_informe_kiro(spec, _report(spec, findings, debts, result), bloqueantes=1)


def test_admite_solo_contradiccion_directa_con_pasajes_aprobados_como_bloqueante(
    tmp_path: Path,
) -> None:
    spec = _spec_xs(tmp_path)
    findings = f"""- **severidad:** `HIGH`
  **ámbito:** `CONTRADICCION_DIRECTA`
  **cláusulas afectadas:** `REQ-01.1`, `REQ-01.2`
  **decisión aprobada:** `DEC-XS-01`
  **pasajes incompatibles:** {_pasajes_directos()}
  **qué dice el contrato:** Los dos pasajes ordenan resultados observables incompatibles.
  **recomendación para Spec Architect:** Decidir si corresponde abrir un Change Request."""
    result = "- **Bloqueantes abiertos:** `1`\n**Total: CRITICAL 0, HIGH 1, MEDIUM 0, LOW 0.**"

    verificar_informe_kiro(
        spec, _report(spec, findings, "Sin deudas de plataforma.", result), bloqueantes=1
    )


def test_rechaza_contradiccion_directa_sin_dos_pasajes_aprobados(tmp_path: Path) -> None:
    spec = _spec_xs(tmp_path)
    findings = """- **severidad:** `HIGH`
  **ámbito:** `CONTRADICCION_DIRECTA`
  **cláusulas afectadas:** `REQ-01.1`
  **decisión aprobada:** `DEC-XS-01`
  **pasajes incompatibles:** `—`
  **qué dice el contrato:** Una recomendación fue relabelada como contradicción.
  **recomendación para Spec Architect:** Abrir un Change Request."""
    result = "- **Bloqueantes abiertos:** `1`\n**Total: CRITICAL 0, HIGH 1, MEDIUM 0, LOW 0.**"

    with pytest.raises(AlcanceXSError, match="dos pasajes aprobados incompatibles"):
        verificar_informe_kiro(
            spec, _report(spec, findings, "Sin deudas de plataforma.", result), bloqueantes=1
        )


def test_rechaza_contradiccion_directa_con_pasaje_que_no_es_aprobado(tmp_path: Path) -> None:
    spec = _spec_xs(tmp_path)
    pasajes = f"`REQ-01.1` = `Una recomendación no aprobada.` ↔ `REQ-01.2` = `{_PASAJE_2}`"
    findings = f"""- **severidad:** `CRITICAL`
  **ámbito:** `CONTRADICCION_DIRECTA`
  **cláusulas afectadas:** `REQ-01.1`, `REQ-01.2`
  **decisión aprobada:** `DEC-XS-01`
  **pasajes incompatibles:** {pasajes}
  **qué dice el contrato:** Los pasajes citados supuestamente son incompatibles.
  **recomendación para Spec Architect:** Abrir un Change Request."""
    result = "- **Bloqueantes abiertos:** `1`\n**Total: CRITICAL 1, HIGH 0, MEDIUM 0, LOW 0.**"

    with pytest.raises(AlcanceXSError, match="no coincide con requirements.md aprobado"):
        verificar_informe_kiro(
            spec, _report(spec, findings, "Sin deudas de plataforma.", result), bloqueantes=1
        )


def test_rechaza_recomendacion_funcional_alta_y_referencias_fuera_del_alcance(
    tmp_path: Path,
) -> None:
    spec = _spec_xs(tmp_path)
    findings = """- **severidad:** `HIGH`
  **ámbito:** `FUNCIONAL`
  **cláusulas afectadas:** `REQ-01.99`
  **decisión aprobada:** `—`
  **pasajes incompatibles:** `—`
  **qué dice el contrato:** Sugiere cambiar el alcance aprobado.
  **recomendación para Spec Architect:** Abrir un Change Request si el producto lo decide."""
    result = "- **Bloqueantes abiertos:** `1`\n**Total: CRITICAL 0, HIGH 1, MEDIUM 0, LOW 0.**"

    with pytest.raises(AlcanceXSError, match="solo una CONTRADICCION_DIRECTA"):
        verificar_informe_kiro(
            spec, _report(spec, findings, "Sin deudas de plataforma.", result), 1
        )


def test_rechaza_totales_que_no_reconcilian(tmp_path: Path) -> None:
    spec = _spec_xs(tmp_path)
    result = "- **Bloqueantes abiertos:** `0`\n**Total: CRITICAL 0, HIGH 0, MEDIUM 1, LOW 0.**"

    with pytest.raises(AlcanceXSError, match="totales XS no coinciden"):
        verificar_informe_kiro(spec, _report(spec, result=result), bloqueantes=0)


def test_gatekeeper_no_puede_convertir_plataforma_en_bloqueante(tmp_path: Path) -> None:
    spec = _spec_xs(tmp_path)
    platform_high = [{"severity": "HIGH", "scope": "PLATAFORMA", "requirements": []}]

    with pytest.raises(AlcanceXSError, match="solo una CONTRADICCION_DIRECTA"):
        verificar_reporte_gatekeeper(spec, platform_high)

    platform_debt = [{"severity": "MEDIUM", "scope": "PLATAFORMA", "requirements": []}]
    assert verificar_reporte_gatekeeper(spec, platform_debt) == 0


def test_gatekeeper_counts_only_documented_direct_contradiction(tmp_path: Path) -> None:
    spec = _spec_xs(tmp_path)
    finding = [
        {
            "severity": "CRITICAL",
            "scope": "CONTRADICCION_DIRECTA",
            "requirements": ["REQ-01.1", "REQ-01.2"],
            "approved_decision": "DEC-XS-01",
            "contradictory_passages": _pasajes_gatekeeper(),
        }
    ]

    assert verificar_reporte_gatekeeper(spec, finding) == 1


def test_gatekeeper_rechaza_contradiccion_reclasificada_sin_pasajes(tmp_path: Path) -> None:
    spec = _spec_xs(tmp_path)
    finding = [
        {
            "severity": "HIGH",
            "scope": "CONTRADICCION_DIRECTA",
            "requirements": ["REQ-01.1"],
            "approved_decision": "DEC-XS-01",
        }
    ]

    with pytest.raises(AlcanceXSError, match="dos pasajes aprobados"):
        verificar_reporte_gatekeeper(spec, finding)
