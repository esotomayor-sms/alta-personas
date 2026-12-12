# Hallazgos de implementación y handoff a Gate 2

## Artefactos y límites

Cada Feature conserva los hallazgos de implementación, revisión interna y Gate 2 en
`.kiro/specs/FEAT-XXX-<slug>/implementation-findings.yaml`. Es un registro versionado de riesgo,
no un sustituto del informe original. Los hallazgos de auditoría spec-only XS permanecen solamente
en `auditoria-spec-evidencia.md` y `auditoria-xs-alcance.yaml`; no se copian a este registro.

Cada entrada requiere `id`, `origin`, `severity`, `evidence`, `affected_requirement`,
`disposition`, `decision`, `authorized_by`, `reason`, `risk`, `user_impact`, `owner`,
`destination`, `recorded_at` y `closure_criterion`. Los destinos son backlog, otra Feature, un
Change Request o una decisión explícita de no acción. No se borran entradas: una remediación añade
la fecha y evidencia de cierre y cambia su disposición a `CORREGIDO`.

## Handoff

La salida normal requiere `internal-code-review.json` con `APPROVED`. Si queda `REVISE`, el
workflow se pausa. Una persona autorizada puede permitir **solo el inicio de Gate 2**, con
`gate2_exception.authorized: true` y los datos de decisión, autorización, razón y aceptación de
riesgo en el registro. Esta excepción no cambia el veredicto interno, no declara Gate 2 aprobado y
no autoriza Gate 3 o release.

Ejecutar antes de cambiar a `INDEPENDENT_VALIDATION`:

```bash
uv run python -m scripts.sfgf.validar_handoff_gate2 --feature FEAT-XXX
```

El comando falla cerrado si falta la excepción, un finding abierto no fue registrado **una sola
vez**, el ID, origen, severidad o evidencia no coincide con `internal-code-review.json`, o un
`CRITICAL` sigue abierto. `set_status --to INDEPENDENT_VALIDATION` ejecuta el mismo control, así
que no se puede eludir el handoff invocándolo fuera del workflow. El workflow conserva además el
comando explícito antes de la transición para que el motivo del bloqueo quede visible.

## Política por severidad

- **CRITICAL:** se corrige antes de Gate 2. No hay excepción de handoff.
- **HIGH:** se corrige normalmente. Una excepción requiere decisión humana explícita, dueño,
  destino y aceptación de riesgo. Gate 2 decide de forma independiente.
- **MEDIUM:** se corrige o se acepta/difiere con dueño, destino y criterio de cierre antes del
  handoff.
- **LOW:** se registra y se corrige, acepta o difiere con destino y criterio de cierre.

Una disposición nunca borra evidencia. Un cambio de comportamiento o contrato se deriva al Spec
Architect como Change Request, no se decide durante una remediación.

## Historial inmutable de Gate 2 y rechazo

`registrar_gate2` archiva cada resultado bajo
`gate2-history/attempt-NNN-<evaluated-sha>/`. La ruta se crea una vez y no se sobrescribe. El
manifiesto conserva el puntero al último reporte; los anteriores quedan disponibles por intento y
SHA, junto con los anexos que emitió el Gatekeeper.

Tras un `REJECTED`, registrar el artefacto. Los intentos 1 y 2 vuelven a `AGENT_BUILDING`; el
intento 3 pasa a `BLOCKED` y exige decisión humana. La remediación conserva el contrato congelado,
parte del reporte archivado y actualiza el registro de findings. Un cambio de contrato abre un
Change Request. Un `APPROVED` pasa a `CLIENT_SHOWCASE`, pero los MEDIUM/LOW abiertos siguen con
su dueño y destino hasta su cierre.

## Aprendizajes operativos del ciclo

- Cada tipo de informe tiene una ruta canónica única. El agregador lee solamente esas rutas y
  marca `REVISE` de proceso si falta una, para no repetir ni confundir artefactos.
- Un paso ejecuta solo su encargo. Los prompts no reabren SPEC ni amplían el alcance a partir de
  contexto histórico o de un informe ajeno.
- La auditoría XS usa su formato y alcance congelado: recomendaciones y deudas XS no se mezclan
  con hallazgos de implementación o Gate 2.
- Los informes XS deben ser breves, estructurados y reconciliar los totales; la evidencia extensa
  va a sus artefactos, no al resumen.
- Al agotar tres vueltas, el loop se pausa y deja decisión humana registrada. No se simula
  `APPROVED`, no se repite sin límite y una excepción de handoff queda visible para Gate 2.
