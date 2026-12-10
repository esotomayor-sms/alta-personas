# Especificación de Requisitos (`requirements.md`) — `[FEAT-XXX]: [Título de la Feature]`

> **Unidad de Gestión**: `1 Spec == 1 Feature` | **Versión**: `1.0.0` | **Talla**: `[XS/S/M/L]` (`[N] SP`)
> **Estado Gate 1 (Analyze Requirements)**: `[PENDIENTE / LIMPIO]`

> Antes de analizar y firmar, recorré `checklist-transversal.md`: cada pregunta se cierra con una cláusula, una definición o una exclusión explícita.

## 1. Contexto de Negocio y Valor para el Cliente (Preventa & Alcance)
- **Objetivo de Negocio**: `[Explicar qué problema del cliente resuelve esta Feature y cómo se alinea con product.md]`
- **Actores Involucrados**: `[Listar actores definidos en .kiro/steering/product.md]`
- **Precondiciones / Dependencias de Otras Features**: `[Ej. Requiere FEAT-000 y FEAT-001 en estado RELEASED]`
- **Fuera de Alcance de esta Feature (Explicit Out-of-Scope)**:
  - `[Ej. La conciliación bancaria automática se aborda en FEAT-006, no en esta Spec]`

---

## 2. Requisitos Funcionales y Criterios de Aceptación (Notación EARS)

> **Convención Obligatoria EARS**:
> - **Ubiquitous**: `THE <Sistema> SHALL <respuesta cuantificable>`
> - **Event-Driven**: `WHEN <evento>, THE <Sistema> SHALL <respuesta>`
> - **State-Driven**: `WHILE <estado>, THE <Sistema> SHALL <respuesta>`
> - **Unwanted Behavior / Error**: `IF <condición de fallo>, THEN THE <Sistema> SHALL <respuesta>`
> - **Optional**: `WHERE <opción habilitada>, THE <Sistema> SHALL <respuesta>`

### Requisito 1 (`REQ-01`): `[Título del Requisito 1]`
**Historia de Usuario**: Como `[Actor]`, quiero `[acción/capacidad]`, para `[beneficio de negocio medible]`.

#### Criterios de Aceptación (EARS)
- **`REQ-01.1` (Event-Driven)**: `WHEN [evento disparador con datos válidos], THE [Módulo/Sistema] SHALL [comportamiento esperado y cambio de estado].`
- **`REQ-01.2` (Ubiquitous / Invariante)**: `THE [Módulo/Sistema] SHALL [regla que debe cumplirse siempre, ej. precisión decimal, aislamiento por tenant_id].`
- **`REQ-01.3` (Unwanted Behavior)**: `IF [condición inválida o borde, ej. monto <= 0 o recurso de otro tenant], THEN THE [Módulo/Sistema] SHALL [rechazar con código de error específico sin mutar el estado].`

---

### Requisito 2 (`REQ-02`): `[Título del Requisito 2]`
**Historia de Usuario**: Como `[Actor]`, quiero `[acción/capacidad]`, para `[beneficio de negocio medible]`.

#### Criterios de Aceptación (EARS)
- **`REQ-02.1` (State-Driven)**: `WHILE [el recurso se encuentre en estado X], THE [Módulo/Sistema] SHALL [permitir/bloquear operación Y].`
- **`REQ-02.2` (Event-Driven / Idempotencia)**: `WHEN [se reciba una solicitud o evento con un X-Idempotency-Key ya procesado], THE [Módulo/Sistema] SHALL [retornar el resultado original sin duplicar efectos secundarios].`
- **`REQ-02.3` (Unwanted Behavior)**: `IF [el servicio externo falla o excede el timeout de X ms], THEN THE [Módulo/Sistema] SHALL [comportamiento de degradación controlada].`

---

## 3. Requisitos No Funcionales y de Seguridad Específicos de la Feature (`NFR`)
- **`REQ-SEC-01` (Autorización)**: `IF un usuario autenticado solicita o modifica un registro cuyo tenant_id no coincide con su sesión, THEN THE Sistema SHALL retornar HTTP 403/404 y registrar evento de auditoría de seguridad.`
- **`REQ-PERF-01` (Rendimiento)**: `WHEN se ejecute la operación principal bajo una carga de [N] peticiones concurrentes, THE Sistema SHALL responder en menos de [X] ms en el percentil p95.`

---

## 4. Registro de Clarificaciones (Analyze Requirements & Taller Cliente)
| ID Pregunta | Ambigüedad / Gap Detectado por Kiro | Decisión Acordada con el Cliente | Cláusula EARS Actualizada |
| :---: | :--- | :--- | :---: |
| `CLR-01` | `[Ej. ¿Qué ocurre si el descuento supera el monto del carrito?]` | `[El total se trunca a 0.00; nunca genera saldo negativo a favor]` | `REQ-01.2` |

---

## 5. Checklist de Aprobación con el Cliente (Sign-Off Funcional / Demo UAT)
*(Esta misma tabla se utiliza en el Gate 1 para aprobar el alcance y en el Gate 3 durante la Demo UAT con el cliente)*
- [ ] `REQ-01` (`REQ-01.1`, `REQ-01.2`, `REQ-01.3`) — Validado en UAT
- [ ] `REQ-02` (`REQ-02.1`, `REQ-02.2`, `REQ-02.3`) — Validado en UAT
- [ ] `REQ-SEC-01` & `REQ-PERF-01` — Verificados por Antigravity Gatekeeper
