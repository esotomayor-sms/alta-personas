"""Gate de tests sensible a la fase (wave) de una Feature.

Sustituye al antiguo hook `Stop` que corría `tests/unit` en plena fase RED y lo bloqueaba todo.

Salidas (para Kiro hooks):
- 0: OK (o no aplica: no es rama de Feature).
- 1: fallo real; el detalle va a stderr (un `PostTaskExec` con salida != 0 se advierte; un
  `Stop` decide continuar).
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from .helpers import feature_id_from_branch, find_spec, repo_root

FORBIDDEN_IN_RED = ("ImportError", "ModuleNotFoundError", "SyntaxError", "IndentationError")


def _wave_a_validar(tasks_md: str, mode: str = "posttask") -> int | None:
    """Wave cuyo criterio se verifica; `None` si corresponde la suite completa.

    - `posttask` corre al cerrar tareas, así que valida lo recién hecho y no lo que viene: al
      terminar la Wave 1 verifica que los tests recolectan; al terminar la Wave 2 verifica la fase
      RED (no exige verde, que es el criterio de la Wave 3). Si todavía no se hizo nada, parte de la
      primera. Con todas las tareas marcadas ya no hay fase que cerrar: rige la suite completa.
    - `stop` corre al terminar el turno con trabajo a medias: la fase en curso es la primera con
      tareas pendientes (mientras queden tareas de la Wave 3 se exige la suite en verde).
    """
    hechas: dict[int, bool] = {}
    pendientes: dict[int, bool] = {}
    current = 0
    for line in tasks_md.splitlines():
        if line.startswith("## Wave ") or line.startswith("### Wave "):
            digits = "".join(ch for ch in line.split("Wave", 1)[1].split(":", 1)[0] if ch.isdigit())
            if digits:
                current = int(digits)
                hechas.setdefault(current, False)
                pendientes.setdefault(current, False)
        elif current and line.strip().lower().startswith("- [x]"):
            hechas[current] = True
        elif current and line.strip().startswith("- [ ]"):
            pendientes[current] = True
    if not hechas or not any(pendientes.values()):
        return None
    if mode == "stop":
        return next(w for w in sorted(pendientes) if pendientes[w])
    con_trabajo = [w for w, hecha in hechas.items() if hecha]
    return max(con_trabajo) if con_trabajo else min(hechas)


def _collect_ok(returncode: int) -> bool:
    """En la Wave 1 hay stubs y quizá ningún test todavía: pytest sale con 5 y no es un fallo."""
    return returncode in (0, 5)


def _collect_error_text(junit: Path) -> str:
    if not junit.is_file():
        return ""
    try:
        root = ET.parse(junit).getroot()  # noqa: S314 - junit.xml lo genera pytest en esta máquina
    except ET.ParseError:
        return ""
    parts: list[str] = []
    for err in root.iter("error"):
        text = (err.get("message") or "") + " " + (err.text or "")
        parts.append(text)
    return "\n".join(parts)


def _red_ok(junit: Path, returncode: int) -> tuple[bool, str]:
    if returncode == 5:
        return False, "No se recolectó ningún test (exit 5). La fase RED exige tests."
    if returncode not in (0, 1):
        return False, f"pytest terminó con código {returncode}."
    if returncode == 0:
        print("AVISO: todos los tests pasan en la fase RED (posible vacuidad). Revisar aserciones.")
        return True, ""
    error_text = _collect_error_text(junit)
    bad = next((tok for tok in FORBIDDEN_IN_RED if tok in error_text), None)
    if bad:
        return False, f"Fase RED con error de recolección/import ({bad}):\n{error_text[:800]}"
    return True, ""


def run(mode: str) -> int:
    feature = feature_id_from_branch()
    if not feature:
        return 0
    spec = find_spec(feature)
    if not spec:
        print(f"AVISO: rama {feature} sin carpeta de spec", file=sys.stderr)
        return 1
    tasks_path = spec / "tasks.md"
    wave = (
        _wave_a_validar(tasks_path.read_text(encoding="utf-8"), mode)
        if tasks_path.is_file()
        else None
    )
    junit = repo_root() / "junit.xml"
    pytest = ["uv", "run", "pytest", "-q", f"--junitxml={junit}"]

    if wave == 1:
        cmd = [*pytest, "--collect-only", "tests"]
        print("[wave-gate] Wave 1: verificando que los tests recolectan.")
    elif wave == 2:
        cmd = [*pytest, "tests/unit"]
        print("[wave-gate] Wave 2 (RED): se espera que los tests fallen por la razón correcta.")
    elif wave is None:
        print("[wave-gate] Sin waves en tasks.md; suite completa.")
        cmd = [*pytest, "tests", "--hypothesis-profile=ci"]
    else:
        cmd = [*pytest, "tests", "--hypothesis-profile=ci"]
        print(f"[wave-gate] Wave {wave} (GREEN/REFACTOR): suite completa.")

    proc = subprocess.run(cmd, cwd=repo_root(), capture_output=True, text=True)
    if proc.returncode not in (0, 1, 2, 5):
        print(f"[wave-gate] pytest terminó con {proc.returncode}", file=sys.stderr)
        return 1
    if wave == 1:
        ok = _collect_ok(proc.returncode)
        reason = "" if ok else f"Recolección falló:\n{proc.stderr[-800:]}"
    elif wave == 2:
        ok, reason = _red_ok(junit, proc.returncode)
    else:
        ok = proc.returncode == 0
        reason = "" if ok else (proc.stdout + "\n" + proc.stderr)[-800:]
    if not ok:
        print(f"[wave-gate] {reason}", file=sys.stderr)
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["posttask", "stop"], default="posttask")
    args = parser.parse_args()
    return run(args.mode)


if __name__ == "__main__":
    raise SystemExit(main())
