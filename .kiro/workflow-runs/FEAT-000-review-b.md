Veredicto: REVISE

# Validación estricta del transporte de Alta de Persona

El Alta de Persona mantiene la separación prevista: el router convierte el cuerpo HTTP al esquema de entrada y DTO de aplicación, el caso de uso depende del puerto de dominio y `wiring.py` compone el repositorio SQL por petición. La validación de `Content-Type`, que es un encabezado consumido por la API, acepta delimitadores de parámetros sin ningún parámetro. Esto incumple la validación estricta de entradas exigida por `security-policies.md` y permite que solicitudes con `Content-Type` mal formado creen una Persona. Watch for: **confirmed** `application/json;` y `application/json;;charset=utf-8` reciben tratamiento de JSON válido en lugar de `422 ENTRADA_INVALIDA`.

**Verdict**: NEEDS_CHANGES

## High-level view

El control de transporte divide los parámetros de `Content-Type` por punto y coma y descarta los segmentos vacíos. Esa normalización convierte una sintaxis inválida en una solicitud aceptada, por lo que el límite de confianza del encabezado no es estricto.

<details>
<summary>Issues (1)</summary>

1. **Delimitadores vacíos en `Content-Type`** — **confirmed**: rechazar los segmentos vacíos y el punto y coma terminal en `_validar_content_type`; agregar pruebas para `application/json;`, `application/json;;charset=utf-8` y `application/json; ;charset=utf-8`, todas con `422 ENTRADA_INVALIDA`.

</details>

<details>
<summary>Details</summary>

## Sintaxis incompleta de Content-Type aceptada

**confirmed**: `_validar_content_type` separa el valor por el primer `;` y luego construye `param_strs` con `if p.strip()`. El filtro elimina los parámetros vacíos antes de validar `name=value`. Por eso `application/json;` deja `params_part` vacío y se acepta; `application/json;;charset=utf-8` elimina el segmento vacío y también se acepta. Una ejecución contra la aplicación confirmó que el primer valor creó una Persona (`201`) y el segundo alcanzó la validación de negocio (`409 DOCUMENTO_DUPLICADO` por el mismo Documento), en vez de fallar por el encabezado.

`Content-Type` decide cómo se interpreta el cuerpo y por tanto es un encabezado que la Feature consume. La política exige validarlo estrictamente. El validador debe distinguir la ausencia de parámetros, que es válida, de un delimitador sin parámetro, que no lo es. También debe validar cada segmento conservando los vacíos, de modo que los tres valores inválidos respondan `422` sin leer ni procesar el cuerpo como una Alta.

Not tested: la cobertura actual comprueba media types y parámetros con forma `name=value`, pero no delimitadores vacíos. **confirmed**: agregar esos contraejemplos impide que el comportamiento inválido siga sin detección.

</details>

<details>
<summary>File map</summary>

- `src/alta_personas/modules/personas/presentation/router.py` — valida el encabezado y procesa el cuerpo del Alta.
- `src/alta_personas/modules/personas/presentation/schemas.py` — aplica el esquema estricto del payload.
- `src/alta_personas/modules/personas/application/alta_persona.py` — ejecuta el caso de uso mediante el puerto de repositorio.
- `src/alta_personas/modules/personas/domain/ports.py` — define la dependencia de aplicación hacia persistencia.
- `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py` — persiste con SQLAlchemy y traduce el Documento duplicado.
- `src/alta_personas/wiring.py` — compone el servicio y el repositorio por petición.
- `src/alta_personas/shared/web/correlation.py` — limita el cuerpo y evita registrar paths crudos.
- `src/alta_personas/shared/web/problem.py` — genera errores RFC 7807 sin reflejar datos de entrada.
- `tests/integration/test_persona_alta_api.py` — cubre la superficie HTTP existente; faltan los encabezados malformados señalados.

Diff completo: `git diff main -- src tests pyproject.toml`.

</details>
