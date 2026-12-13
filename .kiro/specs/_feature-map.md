# Mapa Maestro de Features (generado)

> Regla: `1 Spec == 1 Feature`. Este archivo lo genera `gen_feature_map.py`; no editar a mano.

## Resumen
- Features: **1** · Spec Points: **1**

### Product Wave 0
| Feature | Estado | Talla | SP | Gate 1 | Gate 2 | Gate 3 |
| :--- | :---: | :---: | :---: | :---: | :--- | :---: |
| [FEAT-000 persona-alta](./FEAT-000-persona-alta/) | `AGENT_BUILDING` | XS | 1 | ✅ | REJECTED (intento 2) | — |

## Grafo de dependencias
```mermaid
flowchart LR
    FEAT000["FEAT-000: persona-alta"]
```

## Ejecución en Kiro

La receta [sf-gf-feature-delivery](../workflows/sf-gf-feature-delivery.workflow.yaml) construye una Feature cuyo Gate 1 ya aprobó el contrato. Este mapa es navegable: sus enlaces llevan a los controles versionados; no ejecuta pasos ni reemplaza sus validadores.

```mermaid
flowchart TD
    PRE["1. Preflight y setup"] --> DESIGN["2. Consistencia de diseño"]
    DESIGN --> TDD["3. TDD y corrección"]
    TDD --> LOGIC["4a. Revisión lógica y TDD"]
    TDD --> ARCH["4b. Revisión arquitectura y seguridad"]
    LOGIC --> AGG["5. Agregación"]
    ARCH --> AGG
    AGG -->|APPROVED| HANDOFF["6. Commit y handoff"]
    AGG -->|REVISE, mientras queden pases| TDD
    AGG -->|máximo agotado| PAUSE["Pausa y decisión humana"]
    PAUSE -->|extensión finita y útil| TDD
    PAUSE -->|cierre con hallazgos| CLOSE["REVISE conservado"]
    PAUSE -->|cambio de contrato| CR["Change Request"]
    HANDOFF -. "CI independiente" .-> GATE2["Gate 2"]
    GATE2 -->|REJECTED| REMEDY["Remediación desde historial"]
    REMEDY -. "nueva evaluación CI" .-> GATE2
    GATE2 -->|APPROVED + verificación CI| SHOWCASE["CLIENT_SHOWCASE"]
    click PRE "../workflows/sf-gf-feature-delivery.workflow.yaml" "Abrir receta"
    click DESIGN "../../scripts/sfgf/validar_workflow.py" "Abrir validador de receta"
    click TDD "../../scripts/sfgf/archive_workflow_artifacts.py" "Abrir archivo de evidencia"
    click AGG "../../scripts/sfgf/validar_informe_revision.py" "Abrir validador de informes"
    click CR "../../docs/sfgf-change-requests.md" "Abrir proceso de Change Request"
    click GATE2 "../../docs/sfgf-gate2-findings-and-handoff.md" "Abrir handoff e historial"
    click REMEDY "../prompts/remediar-gate2.md" "Abrir receta de remediación"
```

Los enlaces `click` se resuelven desde `.kiro/specs/_feature-map.md`. La interacción visual depende del renderer Markdown/Mermaid de GitHub o Kiro: el repositorio no tiene un renderer de navegador ni un activo HTML/JavaScript propio.

### 1. Preflight y setup-worktree

- **Entrada:** `feature_id`, `spec_dir`, `worktree_path`, `progress_path`, una rama `feat/<feature>-*`, contrato `SPEC_APPROVED`, firmas completas de Gate 1 y hash de requisitos.
- **Acción y responsable:** `wf-coder` verifica worktree, contrato y [`check_freeze`](../../scripts/sfgf/check_freeze.py); ejecuta [`archive_workflow_artifacts`](../../scripts/sfgf/archive_workflow_artifacts.py) con `setup`, actualiza progreso y cambia estado.
- **Artefactos:** conserva `design-review.json`, `internal-code-review.json` e informes canónicos previos en `.kiro/workflow-runs/_archive/<Feature>/<versión>/setup/`; no toca `.agents/tasks`.
- **Salida, condición y estado:** solo si el freeze y el archivo pasan, la Feature queda en `AGENT_BUILDING`; cualquier fallo detiene el paso sin comenzar construcción.

### 2. Loop de consistencia de diseño

- **Entrada:** contrato congelado, `requirements.md`, `design.md`, `tasks.md` y steering.
- **Acción y responsable:** `wf-design-reviewer` revisa cobertura, sin regenerar la SPEC, y escribe y relee `design-review.json`.
- **Artefacto y salida:** el `fileCheck` acepta exclusivamente `verdict: APPROVED`; un `REVISE` o archivo ausente no es éxito.
- **Condición y estado:** la receta tiene un pase y `onMaxIterations: pause`. Si no aprueba, queda pausado para intervención humana, no avanza al TDD ni cambia a un estado de aprobación.

### 3. Loop de implementación TDD y corrección

- **Entrada:** tareas aprobadas, código, tests, progreso y, en vueltas posteriores, los findings de `internal-code-review.json` con `REVISE`.
- **Acción y responsable:** `wf-coder` implementa las Waves en TDD. En una corrección reproduce cada finding con un test y aplica el arreglo mínimo; no reabre asuntos no observados ni modifica el contrato.
- **Artefactos:** gates por wave, progreso actualizado y evidencia de pruebas; antes de cada revisión ejecuta el archivo `before-review`, que crea `.kiro/workflow-runs/_archive/<Feature>/<versión>/iteration-NNN/` y libera rutas canónicas.
- **Salida, condición y estado:** el loop permite hasta tres iteraciones y continúa solo si la agregación produce `REVISE`; solo `internal-code-review.json` con `APPROVED` satisface su `fileCheck` y habilita el handoff.

### 4. Revisión interna paralela por iteración

- **Entrada:** código y pruebas de la iteración, contrato, steering y rutas canónicas vacías después del archivo.
- **Acción y responsables:** con unión `all`, el revisor de lógica/TDD y el revisor de arquitectura/seguridad trabajan en paralelo y no leen progreso ni el informe del otro. [`check_workflow`](../../scripts/sfgf/check_workflow.py) conserva la separación de familias de modelos.
- **Artefactos:** cada revisor escribe y relee exclusivamente `<Feature>-review-a.md` o `<Feature>-review-b.md`; cada uno ejecuta el validador [`validar_informe_revision`](../../scripts/sfgf/validar_informe_revision.py) y su primera línea debe ser `Veredicto: APROBADO` o `Veredicto: REVISE`.
- **Salida, condición y estado:** faltante o formato inválido es evidencia de proceso y nunca se interpreta como aprobación. La Feature sigue en `AGENT_BUILDING` hasta que el agregador decida.

### 5. Agregación y control de iteraciones

- **Entrada:** los dos informes actuales, no evidencia archivada.
- **Acción y responsable:** `wf-review-aggregator` valida ambos y escribe `internal-code-review.json`. Si falta cualquiera o el validador rechaza su formato, registra un único finding de proceso con `REVISE`; si ambos son válidos, consolida `APPROVED` o `REVISE`.
- **Salida y condición:** `APPROVED` es la única salida que cruza el `fileCheck`. `REVISE` vuelve al loop mientras haya pases.
- **Al agotar tres pases:** `pause` no es aprobación. La persona responsable revisa el contexto efectivo y la evidencia retenida. Puede conceder una extensión finita solo si otro intento puede ser útil, cerrar con los hallazgos abiertos en `implementation-findings.yaml` y sin veredicto aprobado, o abrir un [Change Request](../../docs/sfgf-change-requests.md) antes de cambiar comportamiento o contrato. No se permite repetir sin límite ni relabelar `REVISE` como `APPROVED`.

### 6. Commit y handoff a validación independiente

- **Entrada:** revisión interna aprobada, contrato sin cambios y evidencia de construcción.
- **Acción y responsable:** `wf-coder` ejecuta `check_freeze`, el [validador de handoff](../../scripts/sfgf/validar_handoff_gate2.py), actualiza progreso, lleva la Feature a `INDEPENDENT_VALIDATION` y hace el commit local. Push y PR son del Agentic Tech Lead o de un paso habilitado aparte.
- **Artefactos y salida:** el commit y `implementation-findings.yaml` conservan la decisión y los hallazgos. Una excepción humana `REVISE`, documentada en la guía de [handoff](../../docs/sfgf-gate2-findings-and-handoff.md), puede permitir solamente una evaluación independiente si el validador la acepta; nunca aprueba, firma, libera ni convierte el veredicto interno.
- **Prevención:** sin `APPROVED` o excepción válida no hay handoff. La excepción no evita la pausa del loop ni autoriza esta receta a ejecutar Gate 2.

### 7. Relación separada con Gate 2, Change Request y auditoría XS

- **Gate 2:** corre solamente como evaluación independiente de CI sobre una rama limpia, fuera de esta receta. Su informe e historial inmutable se archivan por intento; un `REJECTED` vuelve a remediación acotada desde el reporte archivado según [`remediar-gate2.md`](../prompts/remediar-gate2.md). Tras dos rechazos vuelve a `AGENT_BUILDING`; el tercero deja `BLOCKED` para decisión humana. Un `APPROVED` se archiva y CI autentica su registro antes de permitir `CLIENT_SHOWCASE`. Un UAT rechazado vuelve a `AGENT_BUILDING`, invalida esa aprobación y exige una nueva evaluación CI. Esta tarea y este mapa no invocan ni cambian el Gate 2 de FEAT-000.
- **Change Request:** un hallazgo que cambia conducta o contrato pasa al Spec Architect. La nueva versión se abre antes de editar, archiva evidencia anterior y exige nueva auditoría y firmas; las firmas previas no viajan.
- **Auditoría XS:** la [política XS](../../docs/sfgf-xs-audit-policy.md) y la skill local [`sfgf-auditar-spec`](../skills/sfgf-auditar-spec/SKILL.md) limitan la autoridad del auditor al contrato congelado. Recomendaciones y deuda de plataforma no amplían alcance ni se mezclan con findings de implementación o Gate 2.
- **Límite de plataforma:** el repositorio no puede modificar la precedencia de la solicitud original, el estado de repetición ni las señales de finalización del runtime propietario de Kiro. Mitiga con artefactos fail-closed, validación estática y sesiones nuevas cuando el contexto efectivo es contradictorio.

