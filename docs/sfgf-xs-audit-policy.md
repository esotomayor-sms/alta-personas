# Política SF-GF para auditoría spec-only XS

## Regla de autoridad

La SPEC aprobada define el alcance y el comportamiento. La auditoría independiente comprueba el
contrato, pero no puede expandirlo, reabrir una exclusión aprobada ni decidir una corrección. Cada
recomendación se entrega al Spec Architect. Solo el Spec Architect, con la decisión del producto,
decide si abre un Change Request.

Una Feature XS tiene un `auditoria-xs-alcance.yaml` versionado junto con la SPEC. El manifiesto
lista las cláusulas funcionales congeladas, las decisiones aprobadas que las sustentan y las deudas
de plataforma conocidas. No es una firma humana y no modifica `requirements.md` ni `design.md`.

## Clasificación obligatoria

Cada hallazgo de una auditoría XS usa uno de estos ámbitos:

- `CONTRADICCION_DIRECTA`: dos pasajes escritos de la SPEC aprobada ordenan comportamientos
  observables incompatibles. Para bloquear debe ser `CRITICAL` o `HIGH`, citar solo cláusulas
  congeladas, una `decisión aprobada` del manifiesto y los dos pasajes: cada uno identifica una
  cláusula de esa decisión y reproduce exactamente su texto de `requirements.md`.
- `FUNCIONAL`: recomendación sobre claridad, trazabilidad o verificabilidad dentro del
  comportamiento congelado. Solo puede ser `MEDIUM` o `LOW`. No reabre una decisión ni bloquea.
- `PLATAFORMA`: infraestructura, ASGI, protocolo, telemetría, despliegue, rendimiento,
  observabilidad o cobertura futura que no contradice una decisión aprobada. Solo puede ser
  `MEDIUM` o `LOW`. Se registra como deuda con tema, riesgo, origen y siguiente destino.

Por lo tanto, una preferencia, una defensa en profundidad, una integración hipotética o una deuda
no es una contradicción directa. La deuda queda en la evidencia de la auditoría y no invalida una
auditoría aprobada. No requiere una nueva versión, una firma ni una modificación de la SPEC.

## Control ejecutable

`scripts.sfgf.xs_audit_scope` y `registrar_auditoria_spec` aplican la política antes de escribir
evidencia activa. Para Kiro exigen la declaración de alcance, el SHA-256 exacto del manifiesto, la
sección de hallazgos, las deudas y el resultado con totales reconciliados. Para una contradicción
exigen dos pasajes distintos: las cláusulas tienen que estar cubiertas por la decisión aprobada y
cada texto tiene que coincidir con el pasaje de `requirements.md` vigente. Para Gatekeeper exigen
los campos estructurados equivalentes: `scope`, `requirements`, `approved_decision` y
`contradictory_passages` con los dos pares `requirement`/`passage`.

El control rechaza un `HIGH` o `CRITICAL` funcional o de plataforma, una referencia fuera del
manifiesto, un total inflado y cualquier intento de contar una deuda como bloqueante. Solo deriva
`Hallazgos bloqueantes abiertos` desde `CONTRADICCION_DIRECTA`. El control no puede decidir si la
explicación semántica de una contradicción es cierta. Esa comprobación corresponde al Spec Architect
antes de abrir un Change Request.

La independencia se conserva. El auditor debe ser de otra familia que el constructor y el redactor,
y el registro conserva modelo, hashes de contrato, hash de evidencia y resultado. La clasificación
solo limita qué puede bloquear Gate 1.

## Cambio de alcance

Si la recomendación sugiere cambiar comportamiento o alcance, se registra como recomendación o
deuda. El Spec Architect decide si corresponde un Change Request. Si lo abre, se crea una versión
nueva antes de editar el contrato y se repiten análisis y auditoría. Si no lo abre, el contrato
congelado sigue vigente.

## Limitación de contexto de Kiro

El runtime de Kiro puede inyectar un `Original user request` histórico con prioridad declarada. El
repositorio no controla esa precedencia. La recuperación exige una sesión limpia, un prompt vigente
y evidencia leída de vuelta; no reanuda una corrida cuyo contexto quedó congelado. La evidencia
histórica está en `.agents/tasks/investigate-design-consistency-misdirection.md`.
