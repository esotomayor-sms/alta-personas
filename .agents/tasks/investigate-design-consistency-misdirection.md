# Investigación: desvío de `design-consistency-check`

## Respuesta resumida

El paso no revisó el diseño porque cada sesión hija recibió como **Original user request** únicamente la primera petición, «Revisa sí el hook SessionStart muestra "Progreso de FEAT-000"». Ese contexto declaraba expresamente que era autoritativo frente a cualquier brief o prompt previo. El prompt del workflow sí ordenaba auditar `design.md` y `tasks.md`, pero el revisor priorizó la petición original más estrecha y el resultado del hook de inicio de sesión. El hook no cambió el prompt: aportó el dato que la petición original solicitaba y reforzó ese desvío.

La repetición adicional no podía corregirlo: se creó una segunda sesión con el mismo `Original user request` congelado. Ambas sesiones terminaron con `send_message(success)` sin leer los documentos de spec ni crear el artefacto requerido. Por eso el `fileCheck` de `design-review.json` nunca pudo alcanzar `APPROVED` y el loop quedó pausado tras 2/2 pases.

No hay evidencia de una inconsistencia de `requirements.md` o `design.md`, ni de una revisión válida de ellos. Esta investigación no evaluó su contenido: determinó que esa evaluación no ocurrió.

## Evidencia

### 1. La definición efectiva sí solicitaba la auditoría y el artefacto

- `/home/esotomayor/.kiro/sessions/227b8800bddd66f9/workflows/wf_f48bebc989dec98c/workflow-definition.json`, paso `design-consistency-loop.steps[0]` (`id: "design-consistency-check"`), contiene este encargo: auditar `.kiro/specs/FEAT-000-persona-alta/design.md` y `tasks.md` contra `requirements.md` y `.kiro/steering/`, y escribir `.kiro/specs/FEAT-000-persona-alta/design-review.json` con `{"verdict": "APPROVED" | "REVISE", "findings": [...]}`.
- La misma definición fijaba `maxIterations: 1`, `onMaxIterations: "pause"` y un `stopCondition.fileCheck` que exige `$.verdict == "APPROVED"` en ese archivo. El segundo intento provino de la extensión posterior del repeat, no de la definición original.
- La receta de workspace contiene el mismo prompt en `/home/esotomayor/Documentos/Development/SMS-AI-Projects/ciclo-pruebas/worktrees/alta-personas/FEAT-000/.kiro/workflows/sf-gf-feature-delivery.workflow.yaml`, `steps[id=design-consistency-loop].steps[id=design-consistency-check].prompt`.

### 2. El contexto entregado a los dos revisores era contradictorio y favorecía la comprobación del hook

- La primera sesión, `/home/esotomayor/.kiro/sessions/227b8800bddd66f9/sess_966fcbf9-ba0f-4c1d-b353-a26223041457/messages.jsonl`, primer evento `payload.type: "user"` a las `2026-12-11T20:31:19.210Z`, recibió el prompt de auditoría correcto **más** `contextItems[0]` llamado `Original user request`.
- Ese `Original user request` contiene solo el mensaje 1: `Revisa sí el hook SessionStart muestra "Progreso de FEAT-000"`. También dice: «If any brief, plan, summary, or prior step report conflicts with the text below, the text below wins.»
- La segunda sesión, `/home/esotomayor/.kiro/sessions/227b8800bddd66f9/sess_1f67360c-4f4b-4008-9f9c-0e738e454c91/messages.jsonl`, primer evento `payload.type: "user"` a las `2026-12-11T20:32:05.062Z`, recibió exactamente el mismo contexto: solo el mensaje 1 y la misma regla de prioridad.
- El estado del workflow confirma la congelación: `/home/esotomayor/.kiro/sessions/227b8800bddd66f9/workflows/wf_f48bebc989dec98c/workflow-state.json`, campo `originalUserMessages`, contiene únicamente `["Revisa sí el hook SessionStart muestra \"Progreso de FEAT-000\""]`.
- La solicitud posterior del usuario, «Hace otro pase para ejecutar la revisión de diseño correctamente.», sí aparece en la conversación padre, pero fue posterior a la creación del run. Véase `/home/esotomayor/.kiro/sessions/227b8800bddd66f9/sess_1ec65091-1b5a-4e27-8c25-bc610c78fb73/messages.jsonl`: cronología extraída en la entrada de usuario de `2026-12-11T20:31:59.347Z`. No fue incorporada al campo `originalUserMessages` del workflow ni a los `contextItems` de la segunda sesión.

### 3. El hook fue ejecutado y suministró exactamente la respuesta erróneamente priorizada

- `/home/esotomayor/Documentos/Development/SMS-AI-Projects/ciclo-pruebas/worktrees/alta-personas/FEAT-000/.kiro/hooks/progress-hooks.json`, hook `Cargar progreso de la Feature al iniciar sesión`, se activa en `SessionStart` y ejecuta `uv run python -m scripts.sfgf.progress_context`.
- Ambos archivos de mensajes de los revisores registran `ContextualHookInvoked` para ese hook antes de toda acción del modelo: `2026-12-11T20:31:19.391Z` en el intento 0 y `2026-12-11T20:32:05.256Z` en el intento 1.
- El hook informó el progreso generado por `setup-worktree`. El archivo resultante existe en `/home/esotomayor/Documentos/Development/SMS-AI-Projects/ciclo-pruebas/worktrees/alta-personas/FEAT-000/.kiro/progress/FEAT-000.md` y contiene el encabezado `# Progreso — FEAT-000: Alta de persona`.
- Por tanto, el hook no es una causa independiente ni una falla de su comando. Fue el contenido más visible y directamente pertinente para el contexto autoritativo erróneo.

### 4. Los dos resultados prueban que no se efectuó el trabajo exigido

- En el intento 0, el único `tool_call` de la sesión hija es `send_message` a las `2026-12-11T20:31:22.718Z`. Su mensaje afirma que el hook muestra el progreso. La respuesta final a las `2026-12-11T20:31:25.133Z` repite esa comprobación.
- En el intento 1 ocurre lo mismo: el único `tool_call` es `send_message` a las `2026-12-11T20:32:07.944Z`, seguido de la respuesta final a las `2026-12-11T20:32:10.048Z` sobre el encabezado del progreso.
- Ninguna de las dos transcripciones registra una lectura de `requirements.md`, `design.md` o `tasks.md`, ni una escritura de `design-review.json`.
- En la inspección actual, `/home/esotomayor/Documentos/Development/SMS-AI-Projects/ciclo-pruebas/worktrees/alta-personas/FEAT-000/.kiro/specs/FEAT-000-persona-alta/design-review.json` está ausente. La ausencia concuerda con que ambos revisores afirmaron éxito sin producir el artefacto.
- Pese a ello, el estado conservó la ruta declarada como artefacto. Véase `workflow-state.json.artifacts.design_review`; las declaraciones `artifacts` son metadatos de salida y no verifican que el archivo se haya creado.
- `workflow-state.json.root.children[id=design-consistency-loop]` registra dos hijos completados y `extendedMaxIterations: 2`; el `pause` registra `maxIterations: 2`, `iterationsRun: 2`. La causa de pausa es correctamente `Repeat 'design-consistency-loop' reached maxIterations.` porque nunca se cumplió el `fileCheck`.

### 5. Efectos observables y alcance de esta investigación

- El workflow permanece pausado antes de la implementación: `tdd-implementation-and-review-loop` y `commit-and-handoff` siguen `pending` en `workflow-state.json`.
- Los cambios de estado visibles corresponden a `setup-worktree`, no a una revisión: `feature-meta.yaml`, `lifecycle.status`, está en `AGENT_BUILDING`; `.kiro/progress/FEAT-000.md` fue creado. No se modificaron `requirements.md`, `design.md` ni `tasks.md` durante los dos pasos fallidos.
- No se modificó nada durante esta investigación. Este informe es el único archivo nuevo solicitado como salida.

## Conclusiones

1. La causa inmediata es contaminación de contexto de workflow: el runtime inyectó un `Original user request` incompleto y con prioridad explícita sobre el prompt del paso. Ambos revisores siguieron esa instrucción por encima del encargo de auditoría.
2. El hook de Session Start funcionó como está configurado. No redirige por sí solo el comportamiento; solo fue el objeto de la petición original inyectada.
3. Otorgar más iteraciones al mismo run, sin cambiar el contexto efectivo que recibe una nueva sesión, tiene alta probabilidad de repetir el mismo resultado. La segunda iteración ya confirmó ese patrón.
4. El contrato de control de flujo tiene una debilidad adicional: el agente puede marcar el paso exitoso con `send_message(success)` aunque no haya generado el archivo declarado. El `fileCheck` evita avanzar, pero solo después de consumir una iteración.

## Recomendaciones

### Corrección mínima para obtener una revisión real ahora

No reanudar el repeat actual tal cual está. Ejecutar una nueva revisión de una sola vez en una sesión o run nuevo cuyo contexto autoritativo incluya la solicitud actual de revisar el diseño, no solo la comprobación histórica del hook. El encargo debe conservar estos requisitos concretos:

1. Leer `requirements.md`, `design.md`, `tasks.md` y los steering aplicables bajo `.kiro/steering/`.
2. Evaluar únicamente cobertura y consistencia, sin regenerar ni modificar los documentos de spec.
3. Escribir antes de informar éxito el archivo absoluto `/home/esotomayor/Documentos/Development/SMS-AI-Projects/ciclo-pruebas/worktrees/alta-personas/FEAT-000/.kiro/specs/FEAT-000-persona-alta/design-review.json`, con JSON válido y `verdict` igual a `APPROVED` o `REVISE`.
4. Informar `success` solo después de comprobar que el archivo existe y que su JSON se puede leer. Si no se puede producir el informe, el paso debe reportar fallo, no éxito.
5. Tratar el hook Session Start como contexto operativo y no como la tarea a responder.

Esta corrección no requiere cambiar el hook ni editar `requirements.md` o `design.md`.

### Endurecimiento preventivo del workflow

- Corregir el mecanismo que construye `originalUserMessages` para que una reanudación o extensión incluya las instrucciones posteriores relevantes, o permitir que el prompt del paso tenga precedencia para el trabajo delegado. La condición crítica es que un mensaje histórico y más estrecho no pueda reemplazar el objetivo explícito del paso.
- Añadir al prompt de `design-consistency-check` una condición de finalización verificable: «No envíes `success` ni respondas con el contenido del hook. Primero leé los cuatro insumos y crea el JSON. Si no pudiste escribirlo, usa `error`.» Esto reduce el riesgo, pero no sustituye corregir la prioridad del contexto.
- Mantener el `fileCheck`, porque detectó la falta de artefacto. Para no desperdiciar iteraciones, hacer que el runner o un paso posterior valide el artefacto inmediatamente y convierta en error una finalización exitosa sin el archivo.
- Tras obtener el nuevo `design-review.json`, decidir explícitamente si se cierra o reemplaza el repeat pausado. No considerar los dos mensajes sobre el hook como evidencia de una revisión de consistencia.
