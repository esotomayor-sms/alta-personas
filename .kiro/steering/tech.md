---
inclusion: always
---
# Stack y Restricciones de Ingeniería — `alta-personas` (`tech.md`)
## 1. Stack oficial
- **Lenguaje**: Python 3.12+, tipado estricto.
- **Gestión**: exclusivamente `uv` (`uv sync`, `uv run`). Prohibido `pip install` directo, `poetry` o `conda`.
- **API**: FastAPI + Pydantic v2 (`extra="forbid"` en toda entrada).
- **Datos**: SQLAlchemy 2.0 **síncrono**. SQLite en desarrollo y en los tests (el esquema se crea con `metadata.create_all`). Si una Feature necesita PostgreSQL en producción, se declara acá, con su gestor de migraciones, antes de usarlo.
- **Auth**: **No aplica en el ensayo: ver `product.md`.** JWT HS256 con `sub`, `roles`, `exp` y `aud="alta-personas"`. Validación con `pyjwt`.
- **Calidad**: `ruff` (lint + format) y `mypy --strict`.
- **Testing**: `pytest`, `hypothesis` (PBT), `httpx` vía `fastapi.testclient`.
- **Configuración**: variables de entorno `AP_JWT_SECRET` (**No aplica en el ensayo: ver `product.md`.**) y `AP_DATABASE_URL` (opcional, `sqlite:///./alta_personas.db` por defecto), ambas como `SecretStr`.
- **Dependencias permitidas**: solo las de `pyproject.toml`. Cualquier otra requiere actualizar este archivo.
## 2. Comandos estándar
- Instalar: `uv sync`
- Lint y formato: `uv run ruff check . && uv run ruff format --check .`
- Tipos: `uv run mypy src`
- Tests rápidos: `uv run pytest tests/unit -q`
- PBT: `uv run pytest tests/properties --hypothesis-profile=ci`
- Suite completa con cobertura: `uv run pytest --hypothesis-profile=gate --cov=src --cov-fail-under=85` (es exactamente lo que corre el pre-flight del Gate 2).
- Perfiles de Hypothesis: `dev` (50), `ci` (200), `gate` (500, `deadline=None`), registrados en `tests/conftest.py`. **No existe** el flag `--hypothesis-max-examples`.
## 3. Restricciones no negociables
1. **Idempotencia**: **No aplica en el ensayo: ver `product.md`.** Todo `POST` que cambia estado acepta `X-Idempotency-Key`; misma clave y mismo payload devuelven la respuesta original; misma clave con payload distinto es `422 IDEMPOTENCY_KEY_REUSED`.
2. **Transacciones**: cada caso de uso confirma (`commit`) una sola vez, al final; ante error no queda nada persistido.
3. **Tiempo**: el dominio no llama a `date.today()` ni a `datetime.now()`; recibe los instantes de un `Clock` (`now()` aware en UTC). Toda columna de instante escribe y lee en UTC (SQLite descarta el offset de `DateTime(timezone=True)`).
4. **Concurrencia**: **No aplica en el ensayo: ver `product.md`.** La Feature del ensayo no actualiza. Toda tabla mutable tiene columna `version`; las actualizaciones usan `UPDATE ... WHERE id = :id AND version = :version` (control optimista).
5. **Logging**: prohibido `print()` en `src/`; se usa `logging` con `correlation_id`.
6. **Sin secretos en el código** ni en `tests/` (los tests usan un secreto de prueba generado en el propio test).
