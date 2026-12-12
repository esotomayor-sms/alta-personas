# Procedimiento ejecutable de recuperación de FEAT-000

Este procedimiento se ejecuta únicamente desde la rama `recovery/sfgf-xs-gate-policy`. No reanuda,
aborta ni escribe en el workflow pausado `wf_f03e1e0c970565bc`, no mueve
`feat/FEAT-000-persona-alta`, y no implementa la API de Personas. La auditoría v1.9.0 queda como
evidencia histórica bloqueada. No es la auditoría final XS.

FEAT-000 permanece XS. El manifiesto `auditoria-xs-alcance.yaml` congela `REQ-01.1` a `REQ-01.12` y
registra `DEUDA-XS-01` y `DEUDA-XS-02`. `REQ-01.13` y la plataforma ASGI, despliegue, telemetría y
observabilidad no se amplían durante esta recuperación. Una deuda se registra y no invalida una
auditoría final sin contradicciones directas.

## 1. Crear un worktree de auditoría aislado

Definí la ruta de este worktree de recuperación y comprobá la rama y el commit de la rama original,
sin cambiarla. Todo informe, prompt y veredicto de esta recuperación queda bajo `AUDIT_ROOT`.

```bash
RECOVERY_ROOT=/home/esotomayor/Documentos/Development/SMS-AI-Projects/ciclo-pruebas/worktrees/sfgf-recovery-FEAT-000
AUDIT_ROOT="$RECOVERY_ROOT/.agents/tasks/sfgf-xs-gate-recovery-2026-12-11/final-audit"
git -C "$RECOVERY_ROOT" rev-parse --verify recovery/sfgf-xs-gate-policy
[ "$(git -C "$RECOVERY_ROOT" rev-parse feat/FEAT-000-persona-alta)" = 81b29c3602af4a2dff9f5ae2e2d5f90c09ddeb53 ]
mkdir -p "$AUDIT_ROOT"
git -C "$RECOVERY_ROOT" worktree add -b recovery/FEAT-000-final-audit "$AUDIT_ROOT/worktree" recovery/sfgf-xs-gate-policy
```

No ejecutes ningún comando de este procedimiento en el worktree original. La rama temporal contiene
la política y la copia de la SPEC necesarias para una auditoría nueva, pero no avanza la rama
original.

## 2. Validar la política antes de solicitar la auditoría

```bash
cd "$AUDIT_ROOT/worktree"
uv run python -m compileall -q scripts/sfgf
uv run pytest tests/unit/test_xs_audit_scope.py -q
uv run python -m scripts.sfgf.lint_spec --feature FEAT-000
uv run python -m scripts.sfgf.validar_workflow --workspace "$PWD"
uv run python -m scripts.sfgf.check_workflow
```

Los tests de alcance prueban que un `HIGH` de `PLATAFORMA` es rechazado y que una deuda de plataforma
con conteo cero es aceptable. No ejecutes `sign_gate1`, Gate 2 ni
`registrar_auditoria_spec` con evidencia inventada en esta etapa.

## 3. Preparar la auditoría final XS

Usá una sesión y familia de modelo nuevas, distintas del constructor y del redactor. Prepará el
clean-room y la evidencia dentro de `AUDIT_ROOT`; el auditor solo ve el clean-room.

```bash
SPEC=.kiro/specs/FEAT-000-persona-alta
CLEAN="$AUDIT_ROOT/clean-room"
REPORT="$AUDIT_ROOT/FEAT-000-final.informe.md"
mkdir -p "$CLEAN/.kiro"
cp "$SPEC/requirements.md" "$SPEC/design.md" "$SPEC/checklist-transversal.md" "$SPEC/auditoria-xs-alcance.yaml" "$CLEAN/"
cp -r .kiro/steering "$CLEAN/.kiro/steering"
sed -n '/^## Prompt para la sesión del auditor/,/^## Qué garantiza y qué no/{//!p}' .kiro/prompts/auditar-spec.md > "$AUDIT_ROOT/auditor.prompt.md"
sha256sum "$SPEC/auditoria-xs-alcance.yaml"
```

Abrí una sesión nueva sobre `"$CLEAN"`, pegá `"$AUDIT_ROOT/auditor.prompt.md"` y guardá la respuesta
sin editar en `"$REPORT"`. El informe debe cumplir el formato XS del prompt. El auditor no puede
pedir una corrección ni una reapertura: las recomendaciones se elevan al Spec Architect. Si informa
una contradicción directa, debe citar `DEC-XS-01`, las cláusulas congeladas y dos pasajes
incompatibles reproducidos literalmente desde `requirements.md`.

## 4. Registrar sin fabricar firmas

Con un informe real, el registrador valida el SHA, las secciones, los totales y el conteo. Para XS,
`N` es exclusivamente el número de contradicciones directas `CRITICAL` o `HIGH`; una deuda nunca
entra en `N`.

```bash
uv run python -m scripts.sfgf.registrar_auditoria_spec --feature FEAT-000 --ejecutor kiro \
  --modelo <modelo-independiente> --informe "$REPORT" --bloqueantes-abiertos <N> \
  --resumen "Auditoría XS final; recomendaciones y deudas registradas."
git add .kiro/specs/FEAT-000-persona-alta/auditoria-spec.md \
  .kiro/specs/FEAT-000-persona-alta/auditoria-spec-evidencia.md
git commit -m "docs(FEAT-000): register final XS audit"
```

Si `N=0`, las deudas quedan registradas sin bloquear. Si `N>0`, se entrega la contradicción al Spec
Architect. Solo el Spec Architect decide si abre un Change Request. Si lo abre, se versiona la SPEC
antes de editar el contrato y se repite la auditoría; no se corrige por una recomendación del
auditor.

## 5. Integrar la evidencia en la rama de recuperación

El commit anterior existe solo en `recovery/FEAT-000-final-audit`. Antes de cualquier acción de
Gate 1, transferilo explícitamente a `recovery/sfgf-xs-gate-policy`. La transferencia acepta
exclusivamente los dos artefactos de auditoría. No firma Gate 1, no fusiona ni adelanta
`feat/FEAT-000-persona-alta`.

```bash
AUDIT_COMMIT=$(git -C "$AUDIT_ROOT/worktree" rev-parse HEAD)
EXPECTED_FILES=$(printf '%s\n' \
  .kiro/specs/FEAT-000-persona-alta/auditoria-spec.md \
  .kiro/specs/FEAT-000-persona-alta/auditoria-spec-evidencia.md)
ACTUAL_FILES=$(git -C "$AUDIT_ROOT/worktree" diff-tree --no-commit-id --name-only -r \
  "$AUDIT_COMMIT" | sort)
[ "$ACTUAL_FILES" = "$(printf '%s' "$EXPECTED_FILES" | sort)" ]
git -C "$RECOVERY_ROOT" diff --quiet
test -z "$(git -C "$RECOVERY_ROOT" status --porcelain)"
git -C "$RECOVERY_ROOT" branch --show-current | grep -x 'recovery/sfgf-xs-gate-policy'
git -C "$RECOVERY_ROOT" cherry-pick "$AUDIT_COMMIT"
git -C "$RECOVERY_ROOT" diff-tree --no-commit-id --name-only -r HEAD | sort
```

La última salida tiene que contener exactamente los dos archivos de `EXPECTED_FILES`. Si una
verificación falla, no hagas cherry-pick parcial ni ejecutes Gate 1. Conservá el worktree temporal y
entregá el problema para revisión. La evidencia que Gate 1 consume ya está en la rama de
recuperación tras el cherry-pick.

## 6. Continuar fuera de esta recuperación

Tras una auditoría final con `N=0` **e integrada por el paso 5**, las personas autorizadas pueden
ejecutar el Gate 1 normal en la rama de recuperación. Las firmas humanas no se generan por este
procedimiento. Solo después del Gate 1 aprobado se crea un worktree de construcción separado y se
ejecuta Gate 2 en CI. Gate 2 no se simula ni se adelanta aquí.
