# Remediar un rechazo del Gate 2

Receta para una sesión de Kiro **en el mismo worktree** de la Feature, después de que el Gate 2 (que
corre en CI) rechazó la rama. No es una corrida nueva del workflow de construcción: es un arreglo
acotado sobre los hallazgos, reproducible y medible (cuántas vueltas y cuántos hallazgos).

## Antes de empezar
- Estás en el worktree de la Feature y la rama es `feat/FEAT-XXX-*`.
- Tenés el `validation-report.json` del último intento en
  `gate2-history/attempt-NNN-<SHA>/` (o su artefacto del CI). Ese historial es inmutable: no lo
  reemplaces ni borres. Si el pre-flight falló (`pre_flight_checks_passed: false`), los hallazgos
  son del tipo `PREFLIGHT-*`: corregí eso primero; los auditores todavía no corrieron. Actualizá
  `implementation-findings.yaml` para cada hallazgo corregido o diferido, manteniendo su evidencia
  y destino.
- No tocás `requirements.md` ni `design.md`. Si un hallazgo se resuelve cambiando el contrato, no es
  una remediación: es un Change Request y pasa por el Spec Architect.

## Pasos
1. Leé `validation-report.json` y listá **solo** los hallazgos `CRITICAL` y `HIGH`
   (`findings[]`) y las cláusulas `PARTIAL` o `MISSING` de `requirements_traceability[]`. Los
   `MEDIUM` y `LOW` no se tocan en esta vuelta.
2. Por **cada** hallazgo, en este orden:
   1. Escribí primero un test que reproduzca el hallazgo, y comprobá que falla por la razón
      correcta (no por `ImportError`).
   2. Aplicá la corrección mínima en `src/`. No refactorices ni "aproveches" para arreglar otra cosa.
   3. Corré el test y comprobá que pasa.
   4. Si el hallazgo fue un contraejemplo de Hypothesis, fijalo con `@example(...)` junto a la
      propiedad.
3. Corré la suite completa con el mismo perfil que el pre-flight:
   `uv run ruff check . && uv run mypy src && uv run pytest --hypothesis-profile=gate --cov=src --cov-fail-under=85`
4. Verificá que el contrato sigue intacto:
   `uv run python -m scripts.sfgf.check_freeze --feature FEAT-XXX`
5. Hacé commit: `fix(FEAT-XXX): <resumen de los hallazgos corregidos>`, uno por hallazgo si es
   posible. Registrá en el progreso los hallazgos corregidos y la cantidad de vueltas.

## Qué pasa después
Al subir el commit, el CI vuelve a correr el Gate 2. Los auditores no reciben el reporte ni el
historial del intento anterior (el clean-room no tiene `.git`): auditan el código completo
como está, así que una corrección que rompe otra cosa también se detecta. El veredicto anterior
no se reutiliza. Tras el tercer rechazo la Feature pasa a
`BLOCKED` y la decide una persona.
