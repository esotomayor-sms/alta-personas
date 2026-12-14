# Análisis de consolidación del framework SF-GF

## Propósito y evidencia

Este registro consolida los problemas observados durante la recuperación de FEAT-000 y los controles
que quedaron versionados en el framework. No modifica `requirements.md`, `design.md` ni el contrato
congelado de la Feature. Las fuentes operativas son la receta
[`sf-gf-feature-delivery`](../.kiro/workflows/sf-gf-feature-delivery.workflow.yaml), los informes
retenidos en `.kiro/workflow-runs/`, la investigación de desvío de contexto y las guías de
Change Request, handoff y auditoría XS.

FEAT-000 sigue con Gate 2 `PENDING` e intentos `0`. Este análisis no ejecuta, registra, simula ni
aprueba Gate 2.

## Problemas observados y recuperación incorporada

### Contexto de los pasos y validación de salida

La revisión de consistencia de diseño recibió un `Original user request` histórico más estrecho que
el prompt del paso. Dos intentos declararon éxito tras responder al hook de progreso, sin leer el
contrato ni escribir `design-review.json`. El `fileCheck` evitó el avance, pero consumió los pases.

La receta ahora define expresamente el objetivo, los insumos, el artefacto y el fracaso de
`design-consistency-check`: debe leer contrato y steering, escribir y releer JSON con `APPROVED` o
`REVISE`; un artefacto faltante no es éxito. La barrera `fileCheck` queda como control final. El
repositorio no puede cambiar la precedencia que el runtime de Kiro da al contexto original, ni su
estado de repetición ni la semántica de `send_message(success)`. Si el contexto efectivo contradice
el encargo, se conserva la evidencia y se inicia una sesión nueva con la solicitud vigente.

### Loops finitos y decisiones humanas

La receta conserva `onMaxIterations: pause`. La consistencia de diseño tiene un pase y el loop de
TDD/revisión tiene tres. Pausar no aprueba ni permite continuar automáticamente.

Al agotar un loop, la persona responsable revisa el contexto efectivo y la evidencia archivada. Puede
conceder una extensión finita cuando existe una razón concreta para que el nuevo pase sea útil;
cerrar con hallazgos abiertos registrados en `implementation-findings.yaml`, sin cambiar `REVISE` a
`APPROVED`; o abrir un Change Request si la corrección altera comportamiento o contrato. No se
permite un loop ilimitado ni que una excepción de handoff reetiquete una revisión.

### Evidencia por iteración y rutas canónicas

Los revisores paralelos pueden terminar sin producir informe o dejar evidencia de una iteración
anterior en la ruta que usa el agregador. La receta y
[`archive_workflow_artifacts`](../scripts/sfgf/archive_workflow_artifacts.py) separan ambas cosas:

- En setup se archivan `design-review.json`, `internal-code-review.json` e informes canónicos
  anteriores bajo `.kiro/workflow-runs/_archive/<Feature>/<versión>/setup/`.
- Antes de cada revisión interna se archivan el agregado y los dos informes canónicos bajo
  `iteration-NNN/`, sin sobrescritura y sin tocar `.agents/tasks`.
- La revisión lógica/TDD y la de arquitectura/seguridad escriben rutas distintas, las releen y
  tienen unión `all`.
- El agregador lee solo esas dos rutas actuales. Si falta una o no tiene el encabezado esperado,
  produce un único finding de proceso con `REVISE`, nunca una aprobación implícita.

`validar_workflow` comprueba estas barreras y `check_workflow` mantiene familias de modelos
separadas. El archivo por versión e iteración preserva la evidencia para la decisión humana y evita
que un informe antiguo satisfaga un control actual.

### Límite de alcance de auditoría XS

La auditoría spec-only XS no rediseña ni amplía la SPEC. El manifiesto de alcance enumera cláusulas
y decisiones congeladas. Solo una `CONTRADICCION_DIRECTA` trazable a dos pasajes incompatibles puede
bloquear Gate 1. Hallazgos funcionales y deuda de plataforma son recomendaciones no bloqueantes que
van a la evidencia XS, no a `implementation-findings.yaml`.

La skill local [`sfgf-auditar-spec`](../.kiro/skills/sfgf-auditar-spec/SKILL.md) conserva aislamiento,
separación de familias y registro de hashes. El auditor no abre Change Requests ni modifica el
contrato.

### Change Requests, versiones y firmas

Una corrección que cambia el contrato no se decide dentro de una remediación. Se deriva al Spec
Architect y sigue la guía de [Change Requests](sfgf-change-requests.md): `BLOCKED`, `SPECIFYING`,
una versión semántica nueva antes de editar, archivo de evidencia previa, auditoría independiente y
firmas Gate 1 nuevas. Las aprobaciones de la versión anterior no se reutilizan.

El mismo proceso aplica cuando el agotamiento de un loop revela que la única solución altera el
comportamiento acordado. La apertura de versión no borra evidencia de workflows abortados.

### Hallazgos diferidos y handoff

Los hallazgos internos y de Gate 2 se registran en `implementation-findings.yaml` con origen,
evidencia, severidad, decisión, riesgo, impacto, responsable, destino y criterio de cierre. La
disposición puede enviar un hallazgo a backlog, otra Feature, Change Request o decisión explícita;
no elimina su evidencia. `CRITICAL` abierto bloquea el handoff.

El handoff normal requiere revisión interna `APPROVED`, freeze íntegro y
`validar_handoff_gate2`. Una excepción humana de `REVISE` puede permitir únicamente que exista una
evaluación independiente si el validador acepta evidencia completa y no hay `CRITICAL` abierto. La
excepción no aprueba el review, no firma Gate 2, no autoriza Gate 3 ni release. Por ello no sustituye
la decisión humana que sigue a un loop pausado.

### Historial y remediación de Gate 2

Gate 2 es externo a `sf-gf-feature-delivery`: CI evalúa una copia limpia de la rama. Cuando existe
un resultado, su registro conserva informe y adjuntos inmutables por intento en
`gate2-history/attempt-NNN-<sha>/`. La remediación empieza desde ese informe, se limita a sus
hallazgos y vuelve a validar el freeze. Un rechazo en intentos uno o dos retorna a `AGENT_BUILDING`;
el tercero pasa a `BLOCKED` para decisión humana. Una aprobación queda en
`INDEPENDENT_VALIDATION` hasta que CI autentica el registro contra su artefacto y confirma que el
código sigue vigente; solo entonces puede pasar a `CLIENT_SHOWCASE`. Un UAT rechazado conserva su
recibo, invalida ese resultado y vuelve a `AGENT_BUILDING` para una nueva evaluación. Ninguno de
estos casos cierra por sí solo hallazgos diferidos con dueño y destino.

Esta separación impide que el constructor se apruebe a sí mismo. También impide usar esta
consolidación, una receta local o un informe interno como sustituto de un resultado independiente.

### Incidente Gate 2 intento 003: falsos positivos del framework

El intento 003, conservado en `gate2-history/attempt-003-6bda9e3886a46ceaa85a182cdd49392866984be0/`,
expuso dos falsos positivos ajenos al producto. El verificador de referencias contaba un rango cuyo
final inmediato era una línea posterior al EOF aunque la referencia correspondía al contenido real.
El clean-room completo tampoco llevaba `scripts/sfgf` versionado, por lo que el manifiesto y la
selección de pruebas podían informar falsamente que faltaban esas herramientas.

La corrección se mantiene en el Gatekeeper: normaliza solamente un final exactamente `EOF + 1`,
pero rechaza inicios fuera de rango, finales posteriores, rangos invertidos, rutas inexistentes y
no-archivos. El allowlist añade `scripts/sfgf` solo al clean-room completo; `include_code=False` y
todos los controles de denegación permanecen iguales. Esta corrección no cierra, oculta ni
reclasifica los hallazgos reales del intento 003 y no relaja controles de existencia de archivos,
AST de tests ni aislamiento del clean-room.

## Alcance de plataforma y documentación

Los controles implementados son de repositorio: YAML de receta, helpers de archivo, validación
estática, artefactos y documentación. No cambian el runtime propietario de Kiro ni sus skills
instaladas globalmente. En particular, no se puede imponer desde el repositorio la precedencia de
contexto, modificar los contadores de repeat o convertir señales de finalización en verificaciones
nativas.

El [Mapa Maestro generado](../.kiro/specs/_feature-map.md) documenta el recorrido completo en
`Ejecución en Kiro`: entradas, acción, artefactos, condición de salida, estado y responsable por
fase, más la relación CI-only de Gate 2. No hay una aplicación de mapa ni renderer de navegador en
este repositorio. Se valida estáticamente el Markdown, Mermaid y los enlaces; la interacción visual
queda a cargo del renderer Markdown/Mermaid de GitHub o Kiro.

## Resultado de la consolidación

El framework falla cerrado frente a evidencia ausente, evita reutilizar informes de otra iteración,
pausa al agotar sus límites, conserva la decisión humana y separa explícitamente construcción,
handoff, Gate 2 y cambios de contrato. El estado de FEAT-000 no se modifica por esta documentación.
