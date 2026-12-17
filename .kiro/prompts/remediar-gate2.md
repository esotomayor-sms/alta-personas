# Remediar un rechazo del Gate 2

Receta para una sesión de Kiro **en el mismo worktree** de la Feature, después de que el Gate 2 (que
corre en CI) rechazó la rama. No es una corrida nueva del workflow de construcción: es un arreglo
acotado sobre los hallazgos, reproducible y medible.

## Antes de empezar

- Estás en el worktree de la Feature y la rama es `feat/FEAT-XXX-*`.
- Empezá desde el `validation-report.json` archivado e inmutable del último intento en
  `gate2-history/attempt-NNN-<SHA>/`. No reemplaces ni borres esa ruta. Si todavía solo existe el
  artefacto de CI, registralo antes de remediar:
  `uv run python -m scripts.sfgf.registrar_gate2 --feature FEAT-XXX --reporte /ruta/validation-report.json`.
- Si el pre-flight falló (`pre_flight_checks_passed: false`), los hallazgos son `PREFLIGHT-*`:
  corregí esos controles antes de asumir que los auditores corrieron.
- No toques `requirements.md` ni `design.md`. Si un hallazgo exige cambiar el contrato, abrí un
  Change Request y deriválo al Spec Architect. No es una remediación.
- Esta receta empieza solo después de un rechazo ya registrado. No prolonga un loop interno agotado:
  ese loop queda en `pause` hasta que una persona revise el contexto efectivo y los informes
  archivados, y elija una extensión finita, un cierre con hallazgos registrados sin aprobación, o
  un Change Request. Una excepción `REVISE` no relabela el informe como `APPROVED` ni autoriza a
  este prompt a iniciar Gate 2.

## Pasos

1. Leé el reporte archivado y listá **solo** los hallazgos `CRITICAL` y `HIGH` (`findings[]`) y
   las cláusulas `PARTIAL` o `MISSING` de `requirements_traceability[]`. Los `MEDIUM` y `LOW` no
   se tocan en esta vuelta.
2. Incorporá o reconciliá cada hallazgo del reporte en `implementation-findings.yaml`, con origen,
   evidencia, dueño, destino y criterio de cierre. Durante la remediación actualizá su disposición
   y agregá evidencia de cierre, sin borrar la evidencia original.
3. Por **cada** hallazgo, en este orden:
   1. Escribí primero un test que reproduzca el hallazgo y comprobá que falla por la razón correcta.
   2. Aplicá la corrección mínima. No refactorices ni arregles hallazgos ajenos.
   3. Corré el test y comprobá que pasa.
   4. Si el hallazgo fue un contraejemplo de Hypothesis, fijalo con `@example(...)` junto a la
      propiedad.
4. Corré la suite completa con el mismo perfil que el pre-flight:
   `uv run ruff check . && uv run mypy src && uv run pytest --hypothesis-profile=gate --cov=src --cov-fail-under=85`.
5. Verificá que el contrato sigue intacto:
   `uv run python -m scripts.sfgf.check_freeze --feature FEAT-XXX`.
6. Hacé commit: `fix(FEAT-XXX): <resumen de los hallazgos corregidos>`. Registrá en el progreso
   los hallazgos corregidos y la cantidad de vueltas.

## Qué pasa después

Al subir el commit, CI ejecuta una nueva validación independiente. Los auditores no reciben el
reporte ni el historial anterior: auditan el código completo como está. Un `REJECTED` en los
intentos 1 y 2 vuelve la Feature a `AGENT_BUILDING`; el tercero la deja en `BLOCKED` para una
decisión humana. El veredicto anterior no se reutiliza. La clasificación del hallazgo y las
alternativas humanas finitas se documentan en `docs/sfgf-operating-cycle.md`: una remediación no
puede convertir `REVISE` en `APPROVED` ni cambiar el contrato.
