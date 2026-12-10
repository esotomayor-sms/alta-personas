---
inclusion: always
---
# Estructura y Arquitectura Limpia — `alta-personas` (`structure.md`)
## 1. Paquete y capas
```text
src/alta_personas/
├── app.py                      # fábrica FastAPI (`crear_app`): registra middleware, routers y handlers
├── main.py                     # punto de entrada de producción: `app = crear_app(Settings.desde_entorno())`
├── wiring.py                   # composición: arma los servicios con sus repositorios por request
├── tables.py                   # registro de tablas: importa los módulos que las definen (create_all, DER)
├── shared/
│   ├── kernel.py               # Clock, SecurityContext, AppError
│   ├── db.py                   # metadata, engine, sesión
│   ├── settings.py             # Settings (variables AP_*)
│   └── web/                    # auth JWT, ProblemDetails, middleware de contexto
└── modules/
    └── <modulo>/               # tareas
        ├── domain/             # entidades, value objects, máquinas de estado, puertos (Protocol)
        ├── application/        # servicios (casos de uso) y DTOs de respuesta
        ├── infrastructure/     # tablas y repositorios SQL
        └── presentation/       # routers FastAPI y esquemas de entrada
```
Las Features crean estos archivos a medida que los necesitan; `app.py`, `tables.py` y `shared/db.py` ya existen desde el Día 0.
## 2. Reglas de importación (las audita el Gatekeeper)
1. `domain/` no importa `fastapi`, `sqlalchemy`, `httpx`, `os.environ` ni las capas `application/`, `infrastructure/` o `presentation/`. Puede importar `shared/kernel.py`.
2. `application/` recibe los repositorios por `Protocol` definido en `domain/`.
3. `presentation/` no importa `infrastructure/`: obtiene los servicios desde `wiring.py`.
4. Prohibido exponer tablas o filas SQL en respuestas HTTP: las respuestas usan los DTOs de `application/dto.py`; las entradas, los esquemas de `presentation/schemas.py`.
5. `shared/` no depende de ningún `modules/`.
## 3. Tests
```text
tests/
├── unit/            # dominio puro y servicios sobre SQLite en memoria (sin HTTP)
├── properties/      # PBT trazado a PROP-XX (un archivo por Feature)
└── integration/     # API completa con SQLite en memoria
```
Cada test referencia su trazabilidad con marcas `@pytest.mark.req("FEAT-001:REQ-01.1")` y `@pytest.mark.prop("FEAT-001:PROP-01")`, y un comentario `# Spec: FEAT-XXX | Req: ... | Property: ...` al inicio del archivo. Los archivos de `tests/unit/` y `tests/properties/` de una misma Feature llevan **nombres distintos**.
