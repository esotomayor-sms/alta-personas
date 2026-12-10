---
feature_id: "FEAT-XXX"
spec_version: "1.0.0"
updated_at: "YYYY-MM-DDTHH:MM:SSZ"
updated_by: "[agente o persona — ej. wf-coder (workflow run 7) / maria.perez]"
---
<!--
  ARCHIVO DE PROGRESO DE UNA FEATURE (estado operativo compartido entre sesiones)
  Destino: .kiro/progress/FEAT-XXX.md (o BUG-XXX.md). NO va dentro de .kiro/specs/.

  Reglas de uso:
  1. NO es fuente de verdad. Mandan el código, los tests, requirements.md y design.md.
     Leelo para ubicarte y después verificá contra ellos antes de actuar.
  2. Prosa del constructor: el Gatekeeper (Antigravity) y los revisores internos NO deben leerlo.
  3. La sección "Estado actual" la genera un script entre los marcadores sfgf:generated. No editar a mano.
  4. Un solo escritor por wave: el paso orquestador, al cerrar cada wave. Las tareas paralelas no escriben.
  5. Tamaño máximo orientativo: 150 líneas. La bitácora conserva solo las últimas 10 entradas.
  6. Prohibido incluir secretos, tokens, credenciales o datos personales.
  7. Al llegar a RELEASED: pasar las decisiones vigentes a design.md (§ Decisiones de implementación)
     y mover este archivo a .kiro/progress/_archive/.
-->
# Progreso — `[FEAT-XXX]`: `[Título de la Feature]`

> Spec: [`.kiro/specs/FEAT-XXX-<slug>/`](../specs/FEAT-XXX-slug/) · Plan: `tasks.md` · Gestión: `feature-meta.yaml`

## 1. Estado actual
<!-- sfgf:generated:start -->
- **Estado del ciclo de vida**: `[AGENT_BUILDING]`
- **Wave actual**: `[3 (GREEN)]` · Tareas: `[3.1 ✅ · 3.2 🔄 · 3.3 ⏳]`
- **Último commit**: `[a8f4c21]` en `[feat/FEAT-XXX-slug]`
- **Tests**: `[42 OK / 3 fallan]` → `[tests/unit/<mod>/test_use_cases.py::test_idempotencia]`
- **Gate 2**: `[intento 1 — REJECTED — AGY-SEC-001, AGY-FUNC-001]`
<!-- sfgf:generated:end -->

## 2. Próximo paso
`[Una o dos acciones concretas, con el requisito o propiedad que cubren. Ej.: Implementar el chequeo de X-Idempotency-Key en use_cases.py (REQ-02.3, PROP-03).]`

## 3. Decisiones tomadas
> Decisiones de implementación no explícitas en `design.md`. Se pasan a `design.md` al cerrar la Feature.

| ID | Decisión | Motivo | Requisito / Propiedad | Fecha |
| :---: | :--- | :--- | :---: | :---: |
| `D-01` | `[Ej. Bloqueo optimista con columna version en settlement]` | `[Evita deadlocks en el batch nocturno]` | `[REQ-02.2]` | `[YYYY-MM-DD]` |

## 4. Enfoques descartados
> Para que la siguiente sesión no los vuelva a intentar.

- `[Ej. Validar idempotencia en el router: se duplicaba en el consumidor de cola. Se movió al caso de uso.]`

## 5. Bloqueos y preguntas abiertas
| ID | Pregunta o bloqueo | Para quién | Estado |
| :---: | :--- | :--- | :---: |
| `Q-01` | `[Ej. ¿El tope de comisión es por tenant o por comercio? REQ-01.2 es ambiguo.]` | `[Spec Architect]` | `[Abierta]` |

> Una pregunta que cambia el comportamiento acordado no se resuelve acá: se eleva al Spec Architect y, si corresponde, entra como Change Request.

## 6. Notas de entorno
- `[Ej. Los tests de integración requieren "docker compose up db"; el puerto 5433 está ocupado en el runner de CI.]`

## 7. Bitácora (últimas 10 entradas)
| Fecha y hora (UTC) | Wave | Autor | Entrada |
| :---: | :---: | :--- | :--- |
| `[YYYY-MM-DD HH:MM]` | `[W3]` | `[wf-coder]` | `[Tarea 3.1 terminada; 3.2 en curso, falla PROP-03 por clave duplicada en concurrencia.]` |
