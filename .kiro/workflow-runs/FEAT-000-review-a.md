Veredicto: REVISE

# Alta de Persona por `POST /personas` con validación estricta y unicidad por Documento

La Feature implementa el Alta de una Persona sobre FastAPI con las cuatro capas de `structure.md`: validación de forma en `presentation/`, Mayoría de edad como regla pura de `domain/`, unicidad del Documento delegada en la restricción `UNIQUE` de SQLite y un caso de uso que confirma una sola vez y revierte ante cualquier error. Un middleware genera el `correlation_id`, rechaza con `413` los `Content-Length` declarados mayores a 8.192 bytes y emite una línea de log por petición. La lógica de dominio y del caso de uso coincide con `design.md`. El problema principal está en los tests: la suite pasa (80 tests, 92 % de cobertura), pero las propiedades PBT verifican mucho menos que lo declarado en `design.md` §4, varios tests no tienen aserciones o aceptan cualquier resultado, y las cláusulas de falla inesperada no tienen ningún test.

Watch for: PROP-01 a PROP-05 no implementan el enunciado ni la estrategia declarados, y PROP-03 usa como oráculo la misma fórmula de Edad que producción (confirmed); `REQ-01.11` y `REQ-01.12` no tienen test y el handler de `500` no se ejecuta nunca (confirmed); el límite real de 8.192 bytes se evalúa dentro del router, después de `Content-Type`, query y enrutamiento, y lee el cuerpo completo sin tope (confirmed).

**Verdict**: NEEDS_CHANGES

## High-level view

El límite de cuerpo está partido en dos lugares. El middleware solo mira `Content-Length`; la medición de los bytes reales ocurre en el router después de leer el cuerpo completo. Un cuerpo de más de 8.192 bytes sin `Content-Length` responde `422` o `404` según el `Content-Type`, la query o la ruta, en lugar de `413`, y además se carga entero en memoria.

El parser de entrada difiere del contrato en dos bordes: rechaza `Content-Type` con parámetros entre comillas (`charset="utf-8"`), que el contrato manda ignorar, y acepta cuerpos en UTF-16. En el camino de `500` falta la línea de log por petición del middleware.

Los PBT son la brecha más grande. PROP-01 fija Hoy en 2024-01-15, descarta el 33 % de los ejemplos con `assume` y casi nunca genera un PASAPORTE con letras; tampoco mira la tabla. PROP-02 prueba un único par de Altas DNI en lugar de una secuencia contra un modelo. PROP-03 reimplementa la fórmula de producción como oráculo y deja fuera el 29 de febrero, las fechas futuras y los años con umbral mayor a 9999. PROP-04 genera cuatro valores fijos de `tipo_documento` y claves extra, sin marcador, sin conteo de filas y sin las familias de `Content-Type`, query, JSON inválido, claves repetidas ni `413`. PROP-05 no captura logs aunque su nombre lo diga.

Los tests unitarios y de integración tienen el mismo patrón: tests sin aserciones (`test_alta_persona_confirma_una_sola_vez`, `test_alta_persona_error_no_persiste`), tests que aceptan cualquier status (`in [201, 422]`, `in [413, 422, 500]`) y ninguna verificación de filas persistidas o no persistidas. La cobertura confirma ramas de validación que ningún test ejecuta: caracteres `C*`, nombres solo blancos, PASAPORTE inválido, fecha imposible, `Content-Type` ausente, JSON inválido, claves repetidas, el `413` por bytes reales y el handler de `500`.

<details>
<summary>Issues (21)</summary>

1. **Límite real fuera del middleware** (MEDIUM, confirmed) — un cuerpo de más de 8.192 bytes sin `Content-Length` responde `422` o `404` antes que `413`. Mover el conteo de bytes al middleware envolviendo `receive`, antes de enrutar.
2. **Lectura del cuerpo sin tope** (MEDIUM, confirmed) — `await request.body()` acumula el cuerpo completo antes de medirlo. Cortar la lectura en el byte 8.193 como pide `design.md` §3.2.
3. **Test de `413` real que no ejercita el camino** (MEDIUM, confirmed) — `test_cuerpo_sin_content_length_mayor_8192_responde_413` envía `Content-Length`. Enviar el cuerpo en chunks y combinarlo con `Content-Type` inválido, query y `/personas/`.
4. **`Content-Type` con quoted-string rechazado** (LOW, confirmed) — `charset="utf-8"` da `422`. Aceptar `token=quoted-string` en los parámetros y agregar el caso al test.
5. **Cuerpos UTF-16/UTF-32 aceptados** (LOW, confirmed) — `json.loads(bytes)` autodetecta la codificación. Decodificar como UTF-8 estricto y responder `422` si falla.
6. **Sin línea de log por petición en el `500`** (LOW, confirmed) — el middleware no registra la petición cuando el caso de uso lanza. Registrar en un `try/finally` o mover el handler de `500` dentro del middleware.
7. **Traceback relanzado al servidor ASGI** (LOW, likely) — `ServerErrorMiddleware` relanza la excepción y el servidor registra su mensaje. Resolver junto con `DEUDA-XS-01` o capturar la excepción dentro de la app.
8. **PROP-01 más estrecha que lo declarado** (HIGH, confirmed) — Hoy fijo, nacimientos 1950-2005, sin conjunto exacto de claves, sin `str(UUID(id)) == id`, sin fila verificada, 33 % de descarte por `assume` y casi sin PASAPORTE con letras. Generar Hoy y el número según el tipo con alfabeto ASCII y consultar la tabla.
9. **PROP-02 sin modelo** (HIGH, confirmed) — solo dos Altas DNI. Implementar la secuencia de 1 a 20 Altas sobre un pool de 1 a 4 Documentos de ambos tipos, con modelo, conteo final y datos de la primera Alta.
10. **PROP-03 con el oráculo de producción** (HIGH, confirmed) — el test copia la fórmula de Edad. Usar el oráculo `umbral(nac)` de `design.md`, generar Hoy, cubrir hasta 9999-12-31, agregar los `@example` del 29 de febrero y verificar que el `422` no crea filas.
11. **PROP-04 casi vacía** (HIGH, confirmed) — cuatro valores de `tipo_documento` y claves extra con valor constante. Implementar las familias de mutación declaradas con marcador `MRK`, Persona sembrada, conteo de filas, encabezados y la rama `413`.
12. **PROP-05 sin captura de logs** (HIGH, confirmed) — no hay handler de logs, no se buscan `numero_documento` ni `fecha_nacimiento`, no se miran encabezados y la segunda aserción no puede fallar. Capturar `LogRecord` en el logger raíz con `DEBUG` e inspeccionar mensaje, `args` y extras para todas las variantes declaradas.
13. **Tests de logs que solo ven el mensaje** (MEDIUM, confirmed) — `TestLogsSinDatos` y `TestCR06Logs413` usan `StreamHandler` sin formato y no miran `args` ni extras. Inspeccionar los `LogRecord` completos.
14. **Tests unitarios sin aserciones** (HIGH, confirmed) — `test_alta_persona_confirma_una_sola_vez`, `test_alta_persona_error_no_persiste` y `test_alta_persona_error_revierte` no verifican nada observable. Afirmar la llamada a `revertir` y el estado de la tabla.
15. **Tests que aceptan cualquier status** (MEDIUM, confirmed) — `in [201, 422]` y `in [413, 422, 500]` en Content-Type ausente, frontera de 8.192, cuerpo grande y lifespan. Fijar el status esperado y construir los casos para que lleguen a la rama que dicen probar.
16. **`REQ-01.11` y `REQ-01.12` sin test** (HIGH, confirmed) — el handler de `500` y el relanzamiento de otros `IntegrityError` no se ejecutan nunca. Agregar las fallas forzadas en `agregar` y `confirmar` y la colisión de `id`, verificando `ERROR_INTERNO`, `correlation_id` y cero filas.
17. **Casos de `design.md` §4 sin test** (MEDIUM, confirmed) — faltan precedencia, claves repetidas, JSON inválido, cuerpo no objeto, `C*`, solo blancos, PASAPORTE inválido, fechas imposibles, email largo, correlación en errores, `404`/`405` con marcadores y error de arranque. Agregarlos como tests concretos.
18. **PBT fuera de `crear_app`** (LOW, confirmed) — los PBT arman su propia app y el fixture de integración reemplaza el `sessionmaker`. Construir el cliente con `crear_app(Settings(sqlite://), ClockFijo)`.
19. **Marcas de trazabilidad incorrectas** (LOW, confirmed) — `pytestmark` aplica PROP-01 a todo el módulo, las marcas siguen la matriz vieja y hay tests sin marca. Alinear con la matriz vigente de `design.md`.
20. **`ruff format --check` falla** (LOW, confirmed) — `tests/integration/test_cr_findings.py` no está formateado. Correr `uv run ruff format`.
21. **Dependencias sin uso o sin declarar en `tech.md`** (LOW, confirmed) — `python-dateutil` y `types-python-dateutil` no se usan; `pydantic-settings` y `pytest-asyncio` no figuran en `tech.md` §1, y los ignores `F401`/`I001` ocultan imports sin uso en tests. Quitar lo que sobra y actualizar `tech.md`.

`REQ-01.13` sigue sin prueba operacional; queda registrada como `DEUDA-XS-01` y no bloquea.

</details>

<details>
<summary>Details</summary>

### Límite real de 8.192 bytes evaluado tarde y sin tope de lectura

`design.md` §3.2 pide que el middleware, "globalmente antes de enrutar", consuma como máximo 8.193 bytes cuando `Content-Length` falta o es falso. `MiddlewareCorrelacion` solo implementa la mitad declarada (`int(content_length) > LIMITE_CUERPO`). La medición real quedó en el handler del router:

```python
body = await request.body()          # lee todo, sin tope
if len(body) > _MAX_CUERPO:          # recién acá el 413
```

y ese bloque corre después de `_validar_content_type` y del chequeo de query. Con un cuerpo de 9.000 bytes enviado en chunks (sin `Content-Length`), una prueba local dio `422` con `Content-Type: text/plain`, `422` con `?q=1` y `404` en `/personas/`. Solo con `application/json`, sin query y en la ruta correcta responde `413`. Eso viola la precedencia de `requirements.md` §3, donde `413` gana sobre `404`, `405` y `422` (confirmed). `request.body()` además acumula el cuerpo completo antes de medirlo, así que un cliente puede mandar megabytes en chunks y el proceso los guarda en memoria (confirmed por lectura; el tamaño exacto depende del servidor ASGI). El arreglo natural es envolver `receive` en el middleware, contar bytes y cortar en el 8.193.

El test que debería cubrir este camino no lo hace: `TestCR02BodySizeLimit.test_cuerpo_sin_content_length_mayor_8192_responde_413` usa `json=`, que hace que httpx envíe `Content-Length`, así que ejercita el rechazo por encabezado. La línea 144 de `router.py` figura sin cobertura.

### Camino de `500`: falta la línea de log y el servidor ve la excepción

El handler de `Exception` lo instala Starlette en `ServerErrorMiddleware`, por fuera de `MiddlewareCorrelacion`. Cuando el caso de uso lanza, `call_next` propaga la excepción y el middleware no llega a su `logger.info("Petición procesada", ...)`. Una prueba local con un `500` forzado registró solo `"Error interno"` y ninguna línea de petición, contra `design.md` §5 ("una línea por petición con método, plantilla de ruta, status, duración y `correlation_id`") y el comentario `CR-06` del propio código (confirmed). Además, `ServerErrorMiddleware` relanza la excepción después de enviar la respuesta (`starlette/middleware/errors.py:186`), con lo que el servidor ASGI registra el traceback con su mensaje. `hide_parameters=True` evita que los valores SQL aparezcan, pero el diseño dice que la app no registra excepciones con su mensaje en ningún logger (likely; el destino concreto de ese traceback es parte de `DEUDA-XS-01`).

### Bordes del parser: `Content-Type` entre comillas y cuerpos UTF-16

El contrato ignora "parámetros sintácticamente válidos". `_validar_content_type` exige `token=token`, y RFC 9110 admite también `token=quoted-string`. `application/json; charset="utf-8"` responde `422` (confirmed por prueba local).

`json.loads(bytes)` detecta UTF-16 y UTF-32 por sí mismo. Una Entrada de Alta válida codificada en UTF-16 respondió `201` en una prueba local (confirmed). RFC 8259 §8.1 exige UTF-8 para JSON intercambiado entre sistemas, y con UTF-16 el límite de 8.192 bytes admite la mitad de caracteres. Decodificar como UTF-8 estricto antes de `json.loads` lo cierra.

### PROP-01 y PROP-02: estrategias más estrechas que lo declarado

PROP-01 declara Hoy generado entre 1950 y 2100, `fecha_nacimiento` desde 1900 hasta Hoy menos 18 años, el conjunto exacto de claves, `str(UUID(id)) == id` y "exactamente una fila más, con esos valores". El test usa siempre `_crear_cliente_test()` con Hoy 2024-01-15, nacimientos entre 1950 y 2005, no compara el conjunto de claves, no verifica la forma canónica del id y no consulta la tabla (confirmed). El número de documento se genera con `st.one_of(st_dni_numero(), st_pasaporte_numero())` independiente del tipo y se filtra con `assume`. Midiendo la estrategia con 2.000 ejemplos, el descarte fue de 33 %, por encima del 20 % de `testing-tdd.md` §2, y solo uno de los ejemplos aceptados fue un PASAPORTE con letras, porque `st_pasaporte_numero` usa las categorías Unicode `Lu` y `Nd` y casi nunca produce ASCII (confirmed). En la práctica, PASAPORTE se prueba con números de DNI.

PROP-02 declara secuencias de 1 a 20 Altas sobre un pool de 1 a 4 Documentos, con los dos tipos, pares de mismo número y distinto tipo, un modelo en el test, conteo final de filas igual a Documentos distintos y conservación de los datos de la primera Alta. El test hace exactamente dos Altas DNI con el mismo número y verifica el `409` (confirmed). No hay modelo, PASAPORTE ni conteo de filas, así que `REQ-01.4` ("no persistir ningún cambio") no tiene evidencia en la propiedad que la matriz le asigna.

### PROP-03: el oráculo es la fórmula de producción

```python
# test
edad = hoy.year - fecha_nacimiento.year
if (hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day):
    edad -= 1
# producción (persona.py)
edad = hoy.year - fecha_nacimiento.year
if (hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day):
    edad -= 1
```

`design.md` define el oráculo como `umbral(nac)`, con el 1 de marzo para nacidos un 29 de febrero y la rama `nac.year + 18 > 9999`, y dice explícitamente "no usa la fórmula de Edad de producción". `testing-tdd.md` §2 prohíbe repetir la fórmula de producción (confirmed). Un error compartido por ambas copias pasaría. Hoy está fijo en 2024-01-15 (que no es 28 de febrero ni 1 de marzo), `delta_dias` cubre de 1924 a 2024, faltan los `@example` del 29 de febrero y de `9999-12-31`, y no se verifica que el `422` no cree filas (confirmed). El `pytest.skip` para años menores a 1900 nunca se alcanza con ese rango.

### PROP-04 y PROP-05: propiedades casi vacías

PROP-04 tiene dos tests. El primero genera `tipo_documento` de un `st.one_of` de cuatro `st.just`, o sea cuatro casos posibles; el segundo genera claves extra con un valor constante `"valor_secreto"` y solo busca ese valor, no la clave (confirmed). Falta todo el resto declarado: marcador `MRK`+`token_hex`, Persona sembrada y conteo de filas, encabezados de la respuesta, campo ausente, tipo equivocado, strings vacíos, solo blancos, largos 101-1000, caracteres `C*`, `numero_documento` y `fecha_nacimiento` inválidos generados, email inválido o largo, cuerpo no objeto o no JSON, claves repetidas, las familias de `Content-Type`, query y la rama `413`. Las cláusulas `REQ-01.6` y `REQ-01.7` quedan sin evidencia generativa.

PROP-05 se llama `test_datos_no_aparecen_en_logs_ni_errores` pero no instala ningún handler de logs (confirmed). En el `409` busca nombre, apellido y email en el cuerpo, pero no `numero_documento` ni `fecha_nacimiento`, ni los encabezados. El segundo test compara con `!=` el nombre contra cada campo de ProblemDetails, que son textos fijos: la aserción no puede fallar mientras los textos sean fijos. Faltan las variantes inválida y `413` con marcadores y la inspección de la configuración de los loggers `alta_personas.*`.

Los dos únicos tests de logs fuera de los PBT (`TestLogsSinDatos` y `TestCR06Logs413`) usan un `StreamHandler` sin formato, que solo vuelca el mensaje constante `"Petición procesada"`. No miran `args` ni los atributos extra de cada `LogRecord`, que es donde el código pone datos (confirmed). El de `CR-06` acepta `"413" in logs or ... or "Petición procesada" in logs`.

### Tests unitarios e integración sin aserciones útiles

En `test_alta_persona_servicio.py`, `test_alta_persona_confirma_una_sola_vez` no tiene ninguna aserción; `test_alta_persona_error_no_persiste` termina con el comentario "verificado implícitamente por el rollback"; `test_alta_persona_error_revierte` no verifica que se llame a `revertir` ni que no queden filas (confirmed). Ninguno consulta la tabla. El test de duplicado no comprueba que la fila original siga intacta.

En `test_persona_alta_api.py`, `test_content_type_ausente_responde_422` acepta `[201, 422]` y en realidad envía `application/json` porque usa `json=`; `test_cuerpo_exacto_8192_bytes_responde_201` arma un `nombre` de miles de caracteres y acepta `[201, 422]`, así que siempre recibe `422` y no prueba la frontera; `test_cuerpo_mayor_8192_bytes_responde_413_o_500` acepta `500`; `test_crear_app_lifespan_crea_tablas` acepta `422` (confirmed). Varios tests de app se limitan a `assert app is not None` o `hasattr`.

### Cláusulas y casos de `design.md` §4 sin test

`REQ-01.11` y `REQ-01.12` no tienen ningún test: no hay falla forzada en `agregar` ni en `confirmar`, ni colisión de `id` que deba dar `500` y no `409`. La cobertura lo confirma: `problem.py` 89-98 (handler de `500`) y `repositorio_sql.py` 56 (relanzar otros `IntegrityError`) nunca se ejecutan (confirmed). También faltan la precedencia (inválida + duplicada da `422`; menor + duplicada da `422`), claves JSON repetidas, JSON inválido, cuerpo no objeto, `Content-Type` ausente, caracteres `C*`, solo blancos, PASAPORTE inválido, fechas imposibles, email de más de 254, `correlation_id` del cuerpo igual al del encabezado en `409`/`413`/`422`/`500`, `404` y `405` con marcadores, y el error de arranque con `AP_DATABASE_URL` inválido sin el valor (confirmed por lectura y por las líneas sin cobertura de `router.py`, `schemas.py`, `db.py` y `settings.py`). `REQ-01.13` no tiene prueba operacional; el informe XS la registra como `DEUDA-XS-01`, así que no bloquea por sí misma.

### Composición distinta a producción en los tests

`design.md` §4 pide probar sobre `crear_app`. Los PBT arman su propia `FastAPI` en `_crear_cliente_test` copiando el registro de middleware, handlers y router, y el fixture `app` de integración reemplaza `app.state.sessionmaker` por uno sin `autoflush=False` ni `expire_on_commit=False` (confirmed). Un cambio en `crear_app` o `crear_sessionmaker` no lo detecta ningún PBT.

### Trazabilidad, formato y dependencias

El módulo PBT aplica `pytestmark = pytest.mark.prop("FEAT-000:PROP-01")` a todos sus tests, así que PROP-02 a PROP-05 quedan también marcadas como PROP-01. Las marcas siguen la matriz vieja que el informe XS ya señaló (PROP-02 → `REQ-01.2`, PROP-03 → `REQ-01.1`/`REQ-01.3`), los tests unitarios de menor de edad y de rollback marcan `REQ-01.3` y `REQ-01.4` en lugar de `REQ-01.5` y `REQ-01.12`, y los tests de `404`, `405`, correlación y PASAPORTE no tienen marca (confirmed). `uv run ruff format --check .` falla en `tests/integration/test_cr_findings.py`. El diff agrega `python-dateutil` y `types-python-dateutil`, que ningún módulo importa, y suma `pydantic-settings` y `pytest-asyncio` sin actualizar `tech.md` §1 (confirmed). `pyproject.toml` también agrega `F401` e `I001` a los ignores de `tests/**`, lo que oculta los imports sin uso de los tests (`MagicMock`, `select`, `crear_app`, `io` en el PBT).

</details>

<details>
<summary>File map</summary>

- `src/alta_personas/app.py`: `crear_app` con engine, sessionmaker y clock en `app.state`, lifespan con `create_all`.
- `src/alta_personas/main.py`, `wiring.py`, `tables.py`: punto de entrada, composición por request y registro de tablas.
- `src/alta_personas/shared/kernel.py`, `settings.py`, `db.py`: `Clock`, `AppError`, `Settings` con `SecretStr`, `crear_engine` con `hide_parameters`.
- `src/alta_personas/shared/web/correlation.py`: `correlation_id`, `413` por `Content-Length`, línea de log.
- `src/alta_personas/shared/web/problem.py`: ProblemDetails y handlers de `AppError`, `404`, `405`, `500`.
- `src/alta_personas/modules/personas/domain/*`: `Persona`, `Documento`, Mayoría de edad, errores y puerto.
- `src/alta_personas/modules/personas/application/*`: `AltaPersona`, `DatosAlta`, `PersonaDTO`.
- `src/alta_personas/modules/personas/infrastructure/*`: tabla `personas` y `RepositorioPersonasSQL`.
- `src/alta_personas/modules/personas/presentation/*`: router con `Content-Type`, query, `413` real, JSON sin duplicados; `EntradaAltaPersona`.
- `tests/properties/test_persona_alta_pbt.py`: PROP-01 a PROP-05.
- `tests/unit/test_persona_dominio.py`, `test_alta_persona_servicio.py`: dominio y caso de uso.
- `tests/integration/test_persona_alta_api.py`, `test_cr_findings.py`: API completa y correcciones CR.
- `pyproject.toml`: dependencias nuevas, ignores de ruff, `asyncio_mode`.

Diff completo: `git diff main -- src tests pyproject.toml`.

</details>
