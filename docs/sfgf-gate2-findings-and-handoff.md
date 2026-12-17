# Hallazgos de implementación y handoff a Gate 2

> Guía operativa relacionada: [ciclo operativo SF-GF](sfgf-operating-cycle.md). Gate 2 se ejecuta
> exclusivamente en CI sobre una rama limpia; esta documentación no autoriza una ejecución local.

## Registro, alcance y creación

Cada Feature crea con `new_feature` el registro versionado
`.kiro/specs/FEAT-XXX-<slug>/implementation-findings.yaml`:

```bash
uv run python -m scripts.sfgf.new_feature --feature FEAT-XXX --slug <slug> --title <titulo> --domain <dominio>
```

El registro conserva hallazgos de implementación, revisión interna y Gate 2. No reemplaza sus
informes de origen. Los hallazgos de auditoría spec-only XS permanecen exclusivamente en
`auditoria-spec-evidencia.md` y `auditoria-xs-alcance.yaml`; nunca se copian al registro de
implementación.

Cada entrada requiere `id`, `origin`, `severity`, `evidence`, `affected_requirement`,
`disposition`, `decision`, `authorized_by`, `reason`, `risk`, `user_impact`, `owner`,
`destination`, `recorded_at` y `closure_criterion`. Los orígenes admitidos son
`internal-review` y `gate2`. Los destinos son backlog, otra Feature, un Change Request o una
decisión explícita de no acción. No se borra evidencia: una remediación agrega fecha y evidencia
de cierre y cambia la disposición a `CORREGIDO`.

## Handoff normal y excepción REVISE

La salida normal requiere `internal-code-review.json` con `APPROVED`. Antes de cambiar a
`INDEPENDENT_VALIDATION`, ejecutar:

```bash
uv run python -m scripts.sfgf.check_freeze --feature FEAT-XXX
uv run python -m scripts.sfgf.validar_handoff_gate2 --feature FEAT-XXX
uv run python -m scripts.sfgf.set_status --feature FEAT-XXX --to INDEPENDENT_VALIDATION
```

Si la revisión queda en `REVISE`, el workflow se pausa. Una persona autorizada puede permitir
**solo el inicio de Gate 2** si `gate2_exception.authorized: true` contiene la decisión,
autorización, razón y aceptación de riesgo, y cada finding abierto de la revisión está registrado
una sola vez con evidencia coincidente. `validar_handoff_gate2` falla cerrado ante excepciones o
entradas incompletas, duplicadas, inconsistentes, o un `CRITICAL` abierto. `set_status` aplica el
mismo control y no permite eludirlo.

La excepción no modifica el veredicto interno, no firma Gate 2 y no autoriza Gate 3 ni release.
Un loop interno agotado se pausa para una decisión humana registrada. La persona primero revisa el
contexto efectivo del paso y los informes retenidos bajo `.kiro/workflow-runs/_archive/`; después
elige una sola vía: conceder una extensión finita de iteraciones, cerrar el loop con cada hallazgo
abierto registrado en `implementation-findings.yaml` y sin aprobación, o derivar un cambio de
comportamiento o contrato a un Change Request. Ninguna vía transforma `REVISE` en `APPROVED` ni
repite el loop sin límite. Una excepción `REVISE` solo permite que una validación independiente
pueda iniciarse cuando el validador existente la acepte: no autoriza a esta receta, esta tarea ni a
un agente a ejecutar Gate 2.

## Disposición por severidad

- **CRITICAL:** se corrige antes de Gate 2. No admite excepción de handoff.
- **HIGH:** se corrige normalmente. Una excepción necesita decisión humana explícita, dueño,
  destino y aceptación de riesgo. Gate 2 decide de forma independiente.
- **MEDIUM:** se corrige o se acepta/difiere con dueño, destino y criterio de cierre antes del
  handoff.
- **LOW:** se registra y se corrige, acepta o difiere con destino y criterio de cierre.

Un cambio de comportamiento o contrato se deriva al Spec Architect como Change Request. No se
decide durante una remediación y no se modifica el contrato congelado.

## Archivo inmutable y transiciones tras Gate 2

Cuando CI termina Gate 2, registrar el reporte descargado desde una ruta local inmutable:

```bash
uv run python -m scripts.sfgf.registrar_gate2 --feature FEAT-XXX --reporte /ruta/validation-report.json
```

`registrar_gate2` conserva `validation-report.json` y, cuando estén presentes,
`validation-report.md`, `reporte_qa.md` y el subárbol `attachments` sin enlaces simbólicos bajo
`gate2-history/attempt-NNN-<evaluated-sha>/`. Actualiza el puntero `last_report_path` y el bloque
Gate 2 de `feature-meta.yaml`. La ruta se crea una sola vez y no se sobrescribe. El reporte
archivado es el punto de partida obligatorio de la remediación.

Tras `REJECTED`, los intentos 1 y 2 vuelven a `AGENT_BUILDING`. El tercer rechazo pasa a
`BLOCKED` y requiere decisión humana. Tras `APPROVED`, la Feature queda en
`INDEPENDENT_VALIDATION`: se commitea y CI ejecuta `verificar_gate2`, que coteja el reporte
archivado contra el artefacto de GitHub. Solo una corrida CI exitosa de ese paso, más la comprobación
de que el código sigue siendo el evaluado, permite pasar a `CLIENT_SHOWCASE`. Los hallazgos `MEDIUM`
y `LOW` abiertos conservan dueño y destino hasta el cierre. El siguiente intento se ejecuta solo
después de la remediación y de una nueva validación independiente.

Si UAT registra un recibo rechazado y el contrato sigue siendo correcto, se preserva el recibo en
`gate_3_client_uat_history`, se invalida el resultado Gate 2 y se vuelve de forma controlada a
`AGENT_BUILDING`:

```bash
uv run python -m scripts.sfgf.set_status --feature FEAT-XXX --to AGENT_BUILDING
```

La Feature corrige el bug y vuelve a `INDEPENDENT_VALIDATION`; una aprobación anterior no habilita
el nuevo código y CI debe evaluarlo otra vez. Si UAT requiere otro comportamiento, se abre un Change
Request en lugar de usar esta transición.

## Aprendizajes operativos del ciclo

- Cada tipo de informe tiene una única ruta canónica. El agregador lee solamente esas rutas y
  marca `REVISE` de proceso si falta una, para no repetir ni confundir artefactos.
- Un prompt ejecuta únicamente su encargo. El contexto histórico y los informes de otra etapa no
  reabren SPEC ni amplían el alcance congelado.
- La auditoría XS usa su alcance y formato congelados. Sus recomendaciones y deudas no se mezclan
  con findings de implementación, revisión interna o Gate 2.
- Los informes XS deben ser breves, estructurados y reconciliar sus totales. La evidencia extensa
  queda en sus artefactos de auditoría, no en el resumen.

## Preparación CI y aislamiento
Gate 2 se ejecuta exclusivamente en CI, sobre el SHA de cabeza del PR y checkout limpio. CI publica `gate-report`; `registrar_gate2` archiva un artefacto real y la siguiente CI ejecuta `verificar_gate2`. La transición a Gate 3 consulta esa corrida exitosa y rechaza un reporte fabricado, una atestación fallida o código posterior al SHA evaluado. No hay ejecución local ni simulada. Solo después de esa verificación la sesión UAT separada sigue [Gate 3](sfgf-gate3-showcase.md); `REJECTED` conserva el informe y vuelve a remediación o a Change Request.
