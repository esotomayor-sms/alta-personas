# Ciclo operativo SF-GF

Esta guía reúne los controles operativos de una Feature. Complementa, sin reemplazar, el contrato
congelado, los scripts y la evidencia versionada. El runtime de Kiro decide el contexto, los
contadores de repetición y las señales de finalización. Los controles del repositorio validan
artefactos y fallan cerrados cuando no pueden comprobarlos.

## Roles, evidencia y destino

| Rol | Responsabilidad | Evidencia que produce o verifica | Destino / límite |
| --- | --- | --- | --- |
| Spec Architect | Decide cambios de comportamiento o contrato. | Change Request y nueva versión de spec. | Abre la versión antes de editar; no reutiliza firmas. |
| Constructor (`wf-coder`) | Construye por Waves y aplica correcciones acotadas. | Tests, gates de Wave y progreso. | No modifica el contrato congelado. |
| Revisores internos | Revisan lógica/TDD y arquitectura/seguridad de forma separada. | `FEAT-XXX-review-a.md` y `-review-b.md`. | Primera línea verificable; no leen la otra revisión. |
| Agregador | Consolida solo informes manuales actuales y válidos. | `internal-code-review.json`. | Ausente, irregular o inválido significa `REVISE` de proceso. |
| Responsable humano | Decide después de una pausa o una excepción. | Registro de hallazgos y decisión con riesgo, dueño y destino. | No convierte `REVISE` en `APPROVED`. |
| CI / Gate 2 | Ejecuta la validación independiente y registra su resultado. | Reporte inmutable en `gate2-history/attempt-NNN-<SHA>/`. | No corre desde el workflow ni desde la sesión constructora. |

## Evidencia de revisión interna

Al iniciar una construcción, `archive_workflow_artifacts --phase setup` retira únicamente los
informes canónicos de esa Feature a `.kiro/workflow-runs/_archive/<feature>/<spec-version>/setup`.
Antes de cada revisión paralela, `--phase before-review` conserva la iteración anterior en
`iteration-NNN` y deja vacías las rutas canónicas. El control rechaza rutas externas y enlaces
simbólicos, no sigue evidencia indirecta y nunca toca `.agents/tasks`.

Cada revisor escribe una ruta canónica y ejecuta `validar_informe_revision`. El formato válido
comienza exactamente con `Veredicto: APROBADO` o `Veredicto: REVISE`. El agregador valida ambas
rutas otra vez. Si una falta, es directorio, enlace, ruta externa o tiene una primera línea
incorrecta, escribe un `REVISE` de proceso. Los `fileCheck` solo dejan avanzar al handoff con el
`APPROVED` actual de `internal-code-review.json`.

## Clasificación de hallazgos

| Clase | Definición | Registro y acción |
| --- | --- | --- |
| Bloqueante | Defecto que impide el gate actual, incluido un `CRITICAL` y evidencia manual inválida. | Corregir antes de avanzar. Un `CRITICAL` interno no admite excepción de handoff. |
| Recomendación | Mejora no bloqueante de auditoría o revisión. | Conserva evidencia y dueño; no amplía el contrato ni reabre una Feature XS. |
| Deuda | Riesgo de plataforma o trabajo diferido fuera del contrato. | Registra destino, dueño y criterio de cierre. |
| Excepción autorizada | Decisión humana estrecha y trazable ante un `REVISE` interno. | Autoriza únicamente una futura evaluación independiente. No aprueba, no firma, no libera. |

El registro de implementación y las reglas de severidad están en
[`sfgf-gate2-findings-and-handoff.md`](sfgf-gate2-findings-and-handoff.md). La auditoría XS usa
su evidencia propia y no se mezcla con ese registro.

## Pausas y decisiones humanas acotadas

Los loops de diseño e implementación tienen límites de una y tres iteraciones y usan
`onMaxIterations: pause`. Una pausa no es una aprobación. La persona responsable debe elegir y
dejar evidencia de uno de estos resultados finitos:

1. Conceder una extensión explícita y finita si una vuelta adicional puede resolver hallazgos
   identificados.
2. Cerrar con `REVISE`, conservando los hallazgos abiertos, su dueño, destino y criterio de cierre.
3. Abrir un Change Request si la corrección cambia comportamiento o contrato. La nueva versión se
   abre antes de modificar `requirements.md` o `design.md`.

La excepción `REVISE` se valida uno a uno contra los hallazgos abiertos y solo permite cambiar a
`INDEPENDENT_VALIDATION` para que CI realice Gate 2. No cambia el veredicto interno ni evita la
pausa del workflow.

## Gate 2 y remediación

Gate 2 es una operación de CI sobre una rama limpia. Su workflow no lo ejecuta, simula ni firma.
CI registra el reporte descargado mediante `registrar_gate2` y conserva un historial inmutable.
Un rechazo en los intentos uno y dos devuelve la Feature a `AGENT_BUILDING`; el tercero la deja en
`BLOCKED` para decisión humana. Una aprobación queda en `INDEPENDENT_VALIDATION` hasta que la
siguiente corrida CI autentica el registro; solo entonces puede pasar a `CLIENT_SHOWCASE`. Un UAT
rechazado conserva su recibo, invalida ese resultado y vuelve a `AGENT_BUILDING` para una nueva
evaluación independiente.

La remediación empieza desde el reporte archivado, reproduce cada hallazgo en un test y aplica el
arreglo mínimo. Si exige cambiar el contrato, sigue el proceso de
[Change Request](sfgf-change-requests.md), no una remediación. La receta concreta está en
`.kiro/prompts/remediar-gate2.md`.
