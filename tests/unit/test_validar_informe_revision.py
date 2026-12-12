"""Spec: SF-GF | Req: informes manuales de revisión interna verificables."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.sfgf.validar_informe_revision import InformeRevisionError, validar


@pytest.mark.parametrize(
    ("primera_linea", "esperado"),
    [("Veredicto: APROBADO", "APROBADO"), ("Veredicto: REVISE", "REVISE")],
)
def test_acepta_informe_regular_con_veredicto_exacto(
    tmp_path: Path, primera_linea: str, esperado: str
) -> None:
    report = tmp_path / ".kiro" / "workflow-runs" / "FEAT-999-review-a.md"
    report.parent.mkdir(parents=True)
    report.write_text(f"{primera_linea}\nDetalle.\n", encoding="utf-8")

    assert validar(report, tmp_path) == esperado


@pytest.mark.parametrize(
    "primera_linea",
    ["Veredicto: aprobado", "Veredicto:", "Resultado: APROBADO", " Veredicto: APROBADO", ""],
)
def test_rechaza_primera_linea_malformada(tmp_path: Path, primera_linea: str) -> None:
    report = tmp_path / "report.md"
    report.write_text(f"{primera_linea}\nDetalle.\n", encoding="utf-8")

    with pytest.raises(InformeRevisionError, match="primera línea"):
        validar(report, tmp_path)


def test_rechaza_directorio_o_ruta_inexistente(tmp_path: Path) -> None:
    directory = tmp_path / "directorio"
    directory.mkdir()

    with pytest.raises(InformeRevisionError, match="archivo regular"):
        validar(directory, tmp_path)
    with pytest.raises(InformeRevisionError, match="archivo regular"):
        validar(tmp_path / "ausente.md", tmp_path)


def test_rechaza_ruta_fuera_del_worktree(tmp_path: Path) -> None:
    external = tmp_path.parent / "external.md"
    external.write_text("Veredicto: APROBADO\n", encoding="utf-8")

    with pytest.raises(InformeRevisionError, match="fuera del worktree"):
        validar(external, tmp_path)


def test_rechaza_enlace_simbolico_sin_seguirlo(tmp_path: Path) -> None:
    external = tmp_path.parent / "external.md"
    external.write_text("Veredicto: APROBADO\n", encoding="utf-8")
    report = tmp_path / "report.md"
    report.symlink_to(external)

    with pytest.raises(InformeRevisionError, match="enlace simbólico"):
        validar(report, tmp_path)
    assert external.read_text(encoding="utf-8") == "Veredicto: APROBADO\n"
