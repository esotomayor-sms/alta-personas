# Plan de Tareas de Implementación TDD (`tasks.md`) — `[FEAT-XXX]`

> **Ejecución en Kiro**: Las tareas están estructuradas en **Waves (Ondas)** sobre un grafo de dependencias (DAG) para ejecución concurrente en Kiro (`/spec run FEAT-XXX`).
> **Disciplina Obligatoria**: Primero Interfaces/Contratos (Wave 1) → Primero Pruebas en **RED** (Wave 2) → Implementación en **GREEN** (Wave 3) → Integración, Refactor y Gatekeeper (Wave 4).

---

## Wave 1: Contratos, Modelos de Dominio y Esqueletos (Foundation Wave)
*Objetivo: Crear los tipos, entidades, interfaces de repositorio y firmas de funciones con `NotImplementedError` para habilitar la escritura paralela de tests en la Wave 2.*

- [ ] **Task 1.1**: Definir entidades de dominio, Value Objects, excepciones y firmas de servicios en `src/modules/<mod>/domain/`
  - **Archivos**: `src/modules/<mod>/domain/entities.py`, `src/modules/<mod>/domain/services.py`
  - **Requisitos**: `REQ-01.1`, `REQ-01.2`, `REQ-01.3`, `REQ-02.1`
  - **Dependencias**: Ninguna

- [ ] **Task 1.2**: Definir protocolos de repositorio, comandos/DTOs de aplicación y esquemas Pydantic en `application/` y `presentation/`
  - **Archivos**: `src/modules/<mod>/domain/repositories.py`, `src/modules/<mod>/application/commands.py`, `src/modules/<mod>/presentation/schemas.py`
  - **Requisitos**: `REQ-02.2`, `REQ-02.3`, `REQ-SEC-01`
  - **Dependencias**: Task 1.1

---

## Wave 2: Fase RED — Escritura Paralela de Tests Unitarios y Property-Based Tests
*Objetivo: Escribir todos los tests unitarios y las propiedades de correctitud (PBT) antes de la lógica de negocio. Al cierre de esta Wave, los tests deben existir, compilar y fallar limpiamente (Estado RED).*

- [ ] **Task 2.1 [PBT]**: Implementar *Property-Based Tests* (`Hypothesis`) para `PROP-01`, `PROP-02`, `PROP-03` y `PROP-04`
  - **Archivos**: `tests/properties/test_<feature>_pbt.py`
  - **Propiedades y Requisitos**: `PROP-01` (`REQ-01.1`, `REQ-01.2`), `PROP-02` (`REQ-01.3`), `PROP-03` (`REQ-02.2`), `PROP-04` (`REQ-SEC-01`)
  - **Dependencias**: Task 1.1, Task 1.2

- [ ] **Task 2.2 [TDD Unit]**: Implementar tests unitarios para casos de uso, transiciones de estado y manejo de fallos externos
  - **Archivos**: `tests/unit/modules/<mod>/test_use_cases.py`, `tests/unit/modules/<mod>/test_domain_services.py`
  - **Requisitos**: `REQ-01.1`, `REQ-02.1`, `REQ-02.2`, `REQ-02.3`
  - **Dependencias**: Task 1.1, Task 1.2

---

## Wave 3: Fase GREEN — Implementación Paralela de Dominio, Aplicación e Infraestructura
*Objetivo: Implementar el código de producción hasta lograr que el 100% de los tests de la Wave 2 pasen en verde (Estado GREEN) sin modificar las aserciones de los tests.*

- [ ] **Task 3.1**: Implementar la lógica pura de dominio y máquinas de estado hasta pasar `test_domain_services.py` y las propiedades `PROP-01` y `PROP-02`
  - **Archivos**: `src/modules/<mod>/domain/entities.py`, `src/modules/<mod>/domain/services.py`
  - **Verificación**: `uv run pytest tests/unit/modules/<mod>/test_domain_services.py tests/properties/test_<feature>_pbt.py -k "prop_01 or prop_02"`
  - **Dependencias**: Task 2.1, Task 2.2

- [ ] **Task 3.2**: Implementar casos de uso en `application/` (incluyendo control de idempotencia y manejo de errores) hasta pasar `test_use_cases.py` y `PROP-03`
  - **Archivos**: `src/modules/<mod>/application/use_cases.py`
  - **Verificación**: `uv run pytest tests/unit/modules/<mod>/test_use_cases.py tests/properties/test_<feature>_pbt.py -k "prop_03"`
  - **Dependencias**: Task 2.1, Task 2.2, Task 3.1

- [ ] **Task 3.3**: Implementar modelos ORM, migración y repositorio SQL con aislamiento `tenant_id` (`PROP-04`), más router FastAPI en `presentation/`
  - **Archivos**: `src/modules/<mod>/infrastructure/orm_models.py`, `src/modules/<mod>/infrastructure/sql_repository.py`, `src/modules/<mod>/presentation/router.py`
  - **Requisitos**: `REQ-SEC-01`, `REQ-01.1`, `REQ-02.2`
  - **Dependencias**: Task 3.1, Task 3.2

---

## Wave 4: Fase REFACTOR, Integración E2E y Preparación para Antigravity Gatekeeper
*Objetivo: Verificar la integración de extremo a extremo, ejecutar PBT intensivo, validar cobertura y dejar lista la rama para la auditoría Clean-Room de Antigravity.*

- [ ] **Task 4.1**: Implementar y ejecutar tests de integración de API/Repositorio y plan de pruebas E2E para `agent-browser-qa`
  - **Archivos**: `tests/integration/test_<feature>_api.py`, `tests/e2e/<feature>_test_plan.md`
  - **Requisitos**: Todos (`REQ-01.*`, `REQ-02.*`, `REQ-SEC-01`, `REQ-PERF-01`)
  - **Dependencias**: Task 3.3

- [ ] **Task 4.2**: Ejecutar verificación integral de calidad local y validar el handoff antes de cambiar a `INDEPENDENT_VALIDATION`
  - **Comandos**: `uv run ruff check . && uv run mypy src && uv run pytest --hypothesis-profile=gate --cov=src --cov-fail-under=85`; después `uv run python -m scripts.sfgf.check_freeze --feature FEAT-XXX`, `uv run python -m scripts.sfgf.validar_handoff_gate2 --feature FEAT-XXX` y `uv run python -m scripts.sfgf.set_status --feature FEAT-XXX --to INDEPENDENT_VALIDATION`
  - **Dependencias**: Task 4.1
