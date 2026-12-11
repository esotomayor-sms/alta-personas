# Plan de Tareas de Implementación TDD (`tasks.md`) — `FEAT-000`
> **Ejecución en Kiro**: Las tareas están estructuradas en **Waves (Ondas)** sobre un grafo de dependencias (DAG) para ejecución concurrente en Kiro (`/spec run FEAT-000`).
> **Disciplina Obligatoria**: Primero Interfaces/Contratos (Wave 1) → Primero Pruebas en **RED** (Wave 2) → Implementación en **GREEN** (Wave 3) → Integración, Refactor y Gatekeeper (Wave 4).
> **Trazabilidad**: cada test lleva `@pytest.mark.req("FEAT-000:REQ-01.N")`, y `@pytest.mark.prop("FEAT-000:PROP-NN")` si verifica una propiedad, más el comentario `# Spec: FEAT-000 | Req: ... | Property: ...` al inicio del archivo.
---
## Wave 1: Contratos, Modelos de Dominio y Esqueletos (Foundation Wave)
*Objetivo: Crear los tipos, entidades, interfaces de repositorio y firmas de funciones con `NotImplementedError` para habilitar la escritura paralela de tests en la Wave 2.*
- [ ] **Task 1.1**: Definir el kernel compartido y el dominio de `personas`: `Clock`, `AppError`, `TipoDocumento`, `Documento`, `Persona` (con `__repr__` sin datos), `PersonaMenorDeEdadError`, `DocumentoDuplicadoError`, la firma de `exigir_mayoria_de_edad` y el Protocol `RepositorioPersonas` con `revertir()`
  - **Archivos**: `src/alta_personas/shared/kernel.py`, `src/alta_personas/modules/personas/domain/persona.py`, `src/alta_personas/modules/personas/domain/ports.py`
  - **Requisitos**: `REQ-01.1`, `REQ-01.2`, `REQ-01.3`, `REQ-01.4`
  - **Dependencias**: Ninguna
- [ ] **Task 1.2**: Definir los contratos de aplicación, presentación y composición como esqueletos: `DatosAlta`, `PersonaDTO`, `AltaPersona.ejecutar`, `EntradaAltaPersona`, `Settings`, la tabla `personas`, la firma de `RepositorioPersonasSQL`, el router, los handlers de ProblemDetails, el middleware de correlación y límite de cuerpo de 8.192 bytes, `crear_engine`, `crear_sessionmaker`, `obtener_alta_persona` (sesión por request con cierre en `finally`), `wiring.py`, `main.py` y `crear_app(settings=None, clock=None)`
  - **Archivos**: `src/alta_personas/modules/personas/application/dto.py`, `src/alta_personas/modules/personas/application/alta_persona.py`, `src/alta_personas/modules/personas/presentation/schemas.py`, `src/alta_personas/modules/personas/presentation/router.py`, `src/alta_personas/modules/personas/infrastructure/tabla_personas.py`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py`, `src/alta_personas/shared/settings.py`, `src/alta_personas/shared/db.py`, `src/alta_personas/shared/web/problem.py`, `src/alta_personas/shared/web/correlation.py`, `src/alta_personas/wiring.py`, `src/alta_personas/main.py`, `src/alta_personas/app.py`, `src/alta_personas/tables.py`
  - **Requisitos**: `REQ-01.1`, `REQ-01.2`, `REQ-01.3`, `REQ-01.4`
  - **Dependencias**: Task 1.1
---
## Wave 2: Fase RED — Escritura Paralela de Tests Unitarios y Property-Based Tests
*Objetivo: Escribir todos los tests unitarios y las propiedades de correctitud (PBT) antes de la lógica de negocio. Al cierre de esta Wave, los tests deben existir, compilar y fallar limpiamente (Estado RED).*
- [ ] **Task 2.1 [PBT]**: Implementar los *Property-Based Tests* (`Hypothesis`) de `PROP-01` a `PROP-05` por HTTP, con un `Clock` fijo del test, una base SQLite `sqlite://` con `StaticPool` y `check_same_thread=False`, nueva por ejemplo (create_all/drop_all/dispose), oráculos propios (modelo de Documentos y umbral de 18 años sin usar la fórmula de producción) y los `@example` que fija `design.md` §4
  - **Archivos**: `tests/properties/test_persona_alta_pbt.py`
  - **Propiedades y Requisitos**: `PROP-01` (`REQ-01.1`), `PROP-02` (`REQ-01.2`), `PROP-03` (`REQ-01.1`, `REQ-01.3`), `PROP-04` (`REQ-01.3`, `REQ-01.4`), `PROP-05` (`REQ-01.4`, `REQ-01.2`, `REQ-01.3`)
  - **Dependencias**: Task 1.1, Task 1.2
- [ ] **Task 2.2 [TDD Unit]**: Implementar tests unitarios de dominio (Mayoría de edad en bordes, incluido el 29 de febrero, y `repr(Persona)` sin datos) y del caso de uso sobre SQLite en memoria sin HTTP (alta, duplicado sin cambios, menor de edad sin cambios, un solo `commit`, una llamada a `revertir` y nada persistido si falla `confirmar`)
  - **Archivos**: `tests/unit/test_persona_dominio.py`, `tests/unit/test_alta_persona_servicio.py`
  - **Requisitos**: `REQ-01.1`, `REQ-01.2`, `REQ-01.3`, `REQ-01.4`
  - **Dependencias**: Task 1.1, Task 1.2
---
## Wave 3: Fase GREEN — Implementación Paralela de Dominio, Aplicación e Infraestructura
*Objetivo: Implementar el código de producción hasta lograr que el 100% de los tests de la Wave 2 pasen en verde (Estado GREEN) sin modificar las aserciones de los tests.*
- [ ] **Task 3.1**: Implementar el dominio (`exigir_mayoria_de_edad`, entidades) y el caso de uso `AltaPersona` hasta pasar los tests unitarios
  - **Archivos**: `src/alta_personas/shared/kernel.py`, `src/alta_personas/modules/personas/domain/persona.py`, `src/alta_personas/modules/personas/application/alta_persona.py`, `src/alta_personas/modules/personas/application/dto.py`
  - **Requisitos**: `REQ-01.1`, `REQ-01.2`, `REQ-01.3`
  - **Verificación**: `uv run pytest tests/unit/test_persona_dominio.py tests/unit/test_alta_persona_servicio.py -q`
  - **Dependencias**: Task 2.1, Task 2.2
- [ ] **Task 3.2**: Implementar la infraestructura (tabla con `uq_personas_documento`, repositorio que traduce `IntegrityError` y delega `revertir` en `Session.rollback()`, engine con `hide_parameters=True` y `StaticPool` para `sqlite://` de tests, `Settings`) y la presentación (esquema estricto, router, chequeo de `Content-Type` y query, límite de cuerpo de 8.192 bytes (declarado y real), ProblemDetails, middleware de correlación y logs sin datos), más `wiring.py`, `app.py`, `main.py` y `tables.py`, hasta pasar `PROP-01` a `PROP-05`. Quitar `shared/db.py` del `omit` de cobertura en `pyproject.toml`
  - **Archivos**: `src/alta_personas/modules/personas/infrastructure/tabla_personas.py`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py`, `src/alta_personas/modules/personas/presentation/schemas.py`, `src/alta_personas/modules/personas/presentation/router.py`, `src/alta_personas/shared/db.py`, `src/alta_personas/shared/settings.py`, `src/alta_personas/shared/web/problem.py`, `src/alta_personas/shared/web/correlation.py`, `src/alta_personas/wiring.py`, `src/alta_personas/app.py`, `src/alta_personas/main.py`, `src/alta_personas/tables.py`, `pyproject.toml`
  - **Requisitos**: `REQ-01.1`, `REQ-01.2`, `REQ-01.3`, `REQ-01.4`
  - **Verificación**: `uv run pytest tests/properties/test_persona_alta_pbt.py --hypothesis-profile=ci`
  - **Dependencias**: Task 3.1
---
## Wave 4: Fase REFACTOR, Integración E2E y Preparación para Antigravity Gatekeeper
*Objetivo: Verificar la integración de extremo a extremo, ejecutar PBT intensivo, validar cobertura y dejar lista la rama para la auditoría Clean-Room de Antigravity.*
- [ ] **Task 4.1**: Implementar y ejecutar los tests de integración de la API: un caso por cláusula y por condición de Entrada inválida, la precedencia (`413` antes de procesar el cuerpo y `422` sobre `409`), `404` en `/personas/`, `405` en `GET /personas`, el `500` forzado en `agregar` y en `confirmar` con `correlation_id` en encabezado y cuerpo, sin filas y sin Datos de la Persona en cuerpo, encabezados ni logs, el Alta con `Content-Type: application/json; charset=utf-8`, el Identificador de correlación en cada clase de respuesta (UUID v4 canónico, igual en encabezado y cuerpo, nuevo por petición e ignorando el recibido), el `IntegrityError` ajeno a `uq_personas_documento` como `500`, el Alta sin `email`, los `404` y `405` sin Datos de la Persona, los loggers `alta_personas` sin `propagate=False` ni handlers propios, y el error de arranque con `AP_DATABASE_URL` inválido o `sqlite:` mal formado sin el valor
  - **Archivos**: `tests/integration/test_persona_alta_api.py`
  - **Requisitos**: Todos (`REQ-01.1`, `REQ-01.2`, `REQ-01.3`, `REQ-01.4`)
  - **Dependencias**: Task 3.2
- [ ] **Task 4.2**: Ejecutar la verificación integral de calidad local y `lint_spec --cierre`; recién entonces actualizar `feature-meta.yaml` a `INDEPENDENT_VALIDATION`
  - **Comando**: `uv run ruff check . && uv run ruff format --check . && uv run mypy src && uv run python -m scripts.sfgf.lint_spec --feature FEAT-000 --cierre && uv run pytest --hypothesis-profile=gate --cov=src --cov-fail-under=85`
  - **Dependencias**: Task 4.1

> **Trazabilidad v1.3.0**: las tareas de pruebas deben marcar `REQ-01.1` a `REQ-01.10` según la cláusula atómica que verifican; `PROP-01` cubre `.1-.2`, `PROP-02` `.3-.4`, `PROP-03` `.5-.6`, `PROP-04` `.5-.7` y `PROP-05` `.8-.10`.

- [ ] **Task 4.3**: Declarar y probar la configuración operacional ASGI (`--no-access-log` o `access_log=False`) y la telemetría externa sin PII (`REQ-01.13`).
