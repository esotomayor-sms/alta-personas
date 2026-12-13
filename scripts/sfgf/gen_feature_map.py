"""Genera `_feature-map.md` a partir de los feature-meta.yaml (no se edita a mano).

Salida 0 = OK y archivo generado. Con --check, falla si difiere de lo versionado.
"""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from .helpers import load_yaml, repo_root, spec_dirs

_POINTS = {"XS": 1, "S": 2, "M": 4, "L": 8}


def _gate1(meta: dict[str, Any]) -> str:
    s = (meta.get("lifecycle") or {}).get("gate_1_spec_signoff") or {}
    return "✅" if s.get("client_approved") and s.get("architect_approved") else "—"


def _gate2(meta: dict[str, Any]) -> str:
    g = (meta.get("lifecycle") or {}).get("gate_2_antigravity_validation") or {}
    verdict = g.get("verdict", "PENDING")
    attempts = g.get("attempts", 0)
    return f"{verdict} (intento {attempts})" if verdict != "PENDING" else "—"


def _gate3(meta: dict[str, Any]) -> str:
    s = (meta.get("lifecycle") or {}).get("gate_3_client_uat") or {}
    return "✅" if s.get("accepted") else "—"


def _puntos(metas: list[tuple[Path, dict[str, Any]]]) -> int:
    return sum(_POINTS.get(str((m.get("sizing") or {}).get("t_shirt")), 0) for _, m in metas)


def _ejecucion_en_kiro() -> list[str]:
    """Describe la receta versionada sin sustituir sus controles ejecutables."""
    return [
        "## Ejecución en Kiro",
        "",
        "La receta [sf-gf-feature-delivery](../workflows/sf-gf-feature-delivery.workflow.yaml) "
        "construye una Feature cuyo Gate 1 ya aprobó el contrato. Este mapa es navegable: sus "
        "enlaces llevan a los controles versionados; no ejecuta pasos ni reemplaza sus validadores.",
        "",
        "```mermaid",
        "flowchart TD",
        '    PRE["1. Preflight y setup"] --> DESIGN["2. Consistencia de diseño"]',
        '    DESIGN --> TDD["3. TDD y corrección"]',
        '    TDD --> LOGIC["4a. Revisión lógica y TDD"]',
        '    TDD --> ARCH["4b. Revisión arquitectura y seguridad"]',
        '    LOGIC --> AGG["5. Agregación"]',
        "    ARCH --> AGG",
        '    AGG -->|APPROVED| HANDOFF["6. Commit y handoff"]',
        "    AGG -->|REVISE, mientras queden pases| TDD",
        '    AGG -->|máximo agotado| PAUSE["Pausa y decisión humana"]',
        "    PAUSE -->|extensión finita y útil| TDD",
        '    PAUSE -->|cierre con hallazgos| CLOSE["REVISE conservado"]',
        '    PAUSE -->|cambio de contrato| CR["Change Request"]',
        '    HANDOFF -. "CI independiente" .-> GATE2["Gate 2"]',
        '    GATE2 -->|REJECTED| REMEDY["Remediación desde historial"]',
        '    REMEDY -. "nueva evaluación CI" .-> GATE2',
        '    GATE2 -->|APPROVED + verificación CI| SHOWCASE["CLIENT_SHOWCASE"]',
        '    click PRE "../workflows/sf-gf-feature-delivery.workflow.yaml" "Abrir receta"',
        '    click DESIGN "../../scripts/sfgf/validar_workflow.py" "Abrir validador de receta"',
        '    click TDD "../../scripts/sfgf/archive_workflow_artifacts.py" "Abrir archivo de evidencia"',
        '    click AGG "../../scripts/sfgf/validar_informe_revision.py" "Abrir validador de informes"',
        '    click CR "../../docs/sfgf-change-requests.md" "Abrir proceso de Change Request"',
        '    click GATE2 "../../docs/sfgf-gate2-findings-and-handoff.md" "Abrir handoff e historial"',
        '    click REMEDY "../prompts/remediar-gate2.md" "Abrir receta de remediación"',
        "```",
        "",
        "Los enlaces `click` se resuelven desde `.kiro/specs/_feature-map.md`. La interacción "
        "visual depende del renderer Markdown/Mermaid de GitHub o Kiro: el repositorio no tiene "
        "un renderer de navegador ni un activo HTML/JavaScript propio.",
        "",
        "### 1. Preflight y setup-worktree",
        "",
        "- **Entrada:** `feature_id`, `spec_dir`, `worktree_path`, `progress_path`, una rama "
        "`feat/<feature>-*`, contrato `SPEC_APPROVED`, firmas completas de Gate 1 y hash de "
        "requisitos.",
        "- **Acción y responsable:** `wf-coder` verifica worktree, contrato y "
        "[`check_freeze`](../../scripts/sfgf/check_freeze.py); ejecuta "
        "[`archive_workflow_artifacts`](../../scripts/sfgf/archive_workflow_artifacts.py) con "
        "`setup`, actualiza progreso y cambia estado.",
        "- **Artefactos:** conserva `design-review.json`, `internal-code-review.json` e informes "
        "canónicos previos en `.kiro/workflow-runs/_archive/<Feature>/<versión>/setup/`; no toca "
        "`.agents/tasks`.",
        "- **Salida, condición y estado:** solo si el freeze y el archivo pasan, la Feature queda "
        "en `AGENT_BUILDING`; cualquier fallo detiene el paso sin comenzar construcción.",
        "",
        "### 2. Loop de consistencia de diseño",
        "",
        "- **Entrada:** contrato congelado, `requirements.md`, `design.md`, `tasks.md` y steering.",
        "- **Acción y responsable:** `wf-design-reviewer` revisa cobertura, sin regenerar la SPEC, "
        "y escribe y relee `design-review.json`.",
        "- **Artefacto y salida:** el `fileCheck` acepta exclusivamente `verdict: APPROVED`; un "
        "`REVISE` o archivo ausente no es éxito.",
        "- **Condición y estado:** la receta tiene un pase y `onMaxIterations: pause`. Si no "
        "aprueba, queda pausado para intervención humana, no avanza al TDD ni cambia a un estado "
        "de aprobación.",
        "",
        "### 3. Loop de implementación TDD y corrección",
        "",
        "- **Entrada:** tareas aprobadas, código, tests, progreso y, en vueltas posteriores, los "
        "findings de `internal-code-review.json` con `REVISE`.",
        "- **Acción y responsable:** `wf-coder` implementa las Waves en TDD. En una corrección "
        "reproduce cada finding con un test y aplica el arreglo mínimo; no reabre asuntos no "
        "observados ni modifica el contrato.",
        "- **Artefactos:** gates por wave, progreso actualizado y evidencia de pruebas; antes de "
        "cada revisión ejecuta el archivo `before-review`, que crea "
        "`.kiro/workflow-runs/_archive/<Feature>/<versión>/iteration-NNN/` y libera rutas "
        "canónicas.",
        "- **Salida, condición y estado:** el loop permite hasta tres iteraciones y continúa solo "
        "si la agregación produce `REVISE`; solo `internal-code-review.json` con `APPROVED` "
        "satisface su `fileCheck` y habilita el handoff.",
        "",
        "### 4. Revisión interna paralela por iteración",
        "",
        "- **Entrada:** código y pruebas de la iteración, contrato, steering y rutas canónicas "
        "vacías después del archivo.",
        "- **Acción y responsables:** con unión `all`, el revisor de lógica/TDD y el revisor de "
        "arquitectura/seguridad trabajan en paralelo y no leen progreso ni el informe del otro. "
        "[`check_workflow`](../../scripts/sfgf/check_workflow.py) conserva la separación de "
        "familias de modelos.",
        "- **Artefactos:** cada revisor escribe y relee exclusivamente "
        "`<Feature>-review-a.md` o `<Feature>-review-b.md`; cada uno ejecuta el validador "
        "[`validar_informe_revision`](../../scripts/sfgf/validar_informe_revision.py) y su "
        "primera línea debe ser `Veredicto: APROBADO` o `Veredicto: REVISE`.",
        "- **Salida, condición y estado:** faltante o formato inválido es evidencia de proceso y "
        "nunca se interpreta como aprobación. La Feature sigue en `AGENT_BUILDING` hasta que el "
        "agregador decida.",
        "",
        "### 5. Agregación y control de iteraciones",
        "",
        "- **Entrada:** los dos informes actuales, no evidencia archivada.",
        "- **Acción y responsable:** `wf-review-aggregator` valida ambos y escribe "
        "`internal-code-review.json`. Si falta cualquiera o el validador rechaza su formato, "
        "registra un único finding de proceso con `REVISE`; si ambos son válidos, consolida "
        "`APPROVED` o `REVISE`.",
        "- **Salida y condición:** `APPROVED` es la única salida que cruza el `fileCheck`. "
        "`REVISE` vuelve al loop mientras haya pases.",
        "- **Al agotar tres pases:** `pause` no es aprobación. La persona responsable revisa el "
        "contexto efectivo y la evidencia retenida. Puede conceder una extensión finita solo si "
        "otro intento puede ser útil, cerrar con los hallazgos abiertos en "
        "`implementation-findings.yaml` y sin veredicto aprobado, o abrir un "
        "[Change Request](../../docs/sfgf-change-requests.md) antes de cambiar comportamiento o "
        "contrato. No se permite repetir sin límite ni relabelar `REVISE` como `APPROVED`.",
        "",
        "### 6. Commit y handoff a validación independiente",
        "",
        "- **Entrada:** revisión interna aprobada, contrato sin cambios y evidencia de construcción.",
        "- **Acción y responsable:** `wf-coder` ejecuta `check_freeze`, el "
        "[validador de handoff](../../scripts/sfgf/validar_handoff_gate2.py), actualiza progreso, "
        "lleva la Feature a `INDEPENDENT_VALIDATION` y hace el commit local. Push y PR son del "
        "Agentic Tech Lead o de un paso habilitado aparte.",
        "- **Artefactos y salida:** el commit y `implementation-findings.yaml` conservan la "
        "decisión y los hallazgos. Una excepción humana `REVISE`, documentada en la guía de "
        "[handoff](../../docs/sfgf-gate2-findings-and-handoff.md), puede permitir solamente una "
        "evaluación independiente si el validador la acepta; nunca aprueba, firma, libera ni "
        "convierte el veredicto interno.",
        "- **Prevención:** sin `APPROVED` o excepción válida no hay handoff. La excepción no evita "
        "la pausa del loop ni autoriza esta receta a ejecutar Gate 2.",
        "",
        "### 7. Relación separada con Gate 2, Change Request y auditoría XS",
        "",
        "- **Gate 2:** corre solamente como evaluación independiente de CI sobre una rama limpia, "
        "fuera de esta receta. Su informe e historial inmutable se archivan por intento; un "
        "`REJECTED` vuelve a remediación acotada desde el reporte archivado según "
        "[`remediar-gate2.md`](../prompts/remediar-gate2.md). Tras dos rechazos vuelve a "
        "`AGENT_BUILDING`; el tercero deja `BLOCKED` para decisión humana. Un `APPROVED` se "
        "archiva y CI autentica su registro antes de permitir `CLIENT_SHOWCASE`. Un UAT rechazado "
        "vuelve a `AGENT_BUILDING`, invalida esa aprobación y exige una nueva evaluación CI. Esta "
        "tarea y este mapa no invocan ni cambian el Gate 2 de FEAT-000.",
        "- **Change Request:** un hallazgo que cambia conducta o contrato pasa al Spec Architect. "
        "La nueva versión se abre antes de editar, archiva evidencia anterior y exige nueva "
        "auditoría y firmas; las firmas previas no viajan.",
        "- **Auditoría XS:** la [política XS](../../docs/sfgf-xs-audit-policy.md) y la skill local "
        "[`sfgf-auditar-spec`](../skills/sfgf-auditar-spec/SKILL.md) limitan la autoridad del "
        "auditor al contrato congelado. Recomendaciones y deuda de plataforma no amplían alcance "
        "ni se mezclan con findings de implementación o Gate 2.",
        "- **Límite de plataforma:** el repositorio no puede modificar la precedencia de la "
        "solicitud original, el estado de repetición ni las señales de finalización del runtime "
        "propietario de Kiro. Mitiga con artefactos fail-closed, validación estática y sesiones "
        "nuevas cuando el contexto efectivo es contradictorio.",
        "",
    ]


def _render(metas: list[tuple[Path, dict[str, Any]]]) -> str:
    by_wave: dict[int, list[tuple[Path, dict[str, Any]]]] = defaultdict(list)
    for spec, meta in metas:
        by_wave[meta.get("product_wave", 0)].append((spec, meta))
    lines = [
        "# Mapa Maestro de Features (generado)",
        "",
        "> Regla: `1 Spec == 1 Feature`. Este archivo lo genera `gen_feature_map.py`; "
        "no editar a mano.",
        "",
        "## Resumen",
        f"- Features: **{len(metas)}** · Spec Points: **{_puntos(metas)}**",
        "",
    ]
    for wave in sorted(by_wave):
        lines.append(f"### Product Wave {wave}")
        lines.append("| Feature | Estado | Talla | SP | Gate 1 | Gate 2 | Gate 3 |")
        lines.append("| :--- | :---: | :---: | :---: | :---: | :--- | :---: |")
        for spec, meta in by_wave[wave]:
            sizing = meta.get("sizing") or {}
            lines.append(
                f"| [{meta.get('feature_id')} {meta.get('slug')}](./{spec.name}/) "
                f"| `{(meta.get('lifecycle') or {}).get('status', '?')}` "
                f"| {sizing.get('t_shirt', '?')} | {sizing.get('spec_points', '?')} "
                f"| {_gate1(meta)} | {_gate2(meta)} | {_gate3(meta)} |"
            )
        lines.append("")
    lines.append("## Grafo de dependencias")
    lines.append("```mermaid")
    lines.append("flowchart LR")
    for _, meta in metas:
        fid = str(meta["feature_id"])
        node = f"{fid.replace('-', '')}"
        lines.append(f'    {node}["{fid}: {meta.get("slug", "")}"]')
    for _, meta in metas:
        fid = str(meta["feature_id"])
        node = f"{fid.replace('-', '')}"
        for dep in meta.get("dependencies") or []:
            lines.append(f"    {dep.replace('-', '')} --> {node}")
    lines.append("```")
    lines.append("")
    lines.extend(_ejecucion_en_kiro())
    return "\n".join(lines) + "\n"


class MapaError(Exception):
    """El mapa no se puede generar (por ejemplo, un meta sin `feature_id`)."""


def _contenido() -> str:
    metas = [(spec, load_yaml(spec / "feature-meta.yaml")) for spec in spec_dirs()]
    sin_id = [spec.name for spec, meta in metas if not meta.get("feature_id")]
    if sin_id:
        raise MapaError("falta feature_id en feature-meta.yaml de: " + ", ".join(sin_id))
    return _render(metas)


def regenerar() -> Path:
    """Escribe `.kiro/specs/_feature-map.md` y devuelve su ruta. Lo usan otros scripts."""
    contenido = _contenido()
    destino = repo_root() / ".kiro" / "specs" / "_feature-map.md"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(contenido, encoding="utf-8")
    return destino


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        content = _contenido()
    except MapaError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    target = repo_root() / ".kiro" / "specs" / "_feature-map.md"
    if args.check:
        current = target.read_text(encoding="utf-8") if target.is_file() else ""
        if current != content:
            print(
                "error: _feature-map.md está desactualizado. Ejecutá gen_feature_map.py",
                file=sys.stderr,
            )
            return 1
        return 0
    regenerar()
    print(f"[mapa] {target.relative_to(repo_root())} regenerado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
