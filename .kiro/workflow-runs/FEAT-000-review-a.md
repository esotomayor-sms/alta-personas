Veredicto: REVISE

# Alta de Persona por `POST /personas`: revisión de lógica y de calidad de tests

FEAT-000 implementa el Alta con las cuatro capas de `structure.md`: validación de forma en `presentation/`, Mayoría de edad pura en `domain/`, unicidad por `UNIQUE (tipo_documento, numero_documento)` traducida a `409`, y un solo `commit` con `revertir` ante cualquier error. Las sondas propias sobre el camino feliz, el `409`, la Mayoría de edad y el `500` (falla de `confirmar`, colisión forzada de `id`) no encontraron defectos; el defecto de lógica está en el límite de cuerpo. El problema principal está en los tests. La suite pasa (93 tests, 92 % de cobertura, ruff y mypy limpios), pero las propiedades PBT implementan una fracción de lo que declara `design.md` §4, varios tests unitarios e integraciones no tienen postcondición, y de 12 mutaciones deliberadas del código, 11 sobreviven a la suite completa.

**Watch for**: el límite real de 8.192 bytes se aplica en el router después de leer el cuerpo entero, sin tope, y pierde la precedencia frente a `422`/`405` (confirmed). PROP-03 usa como oráculo la misma fórmula de Edad que producción y PROP-05 no captura ningún log (confirmed). Ninguna prueba ejercita el `500` ni cuenta filas tras un `422`, y un mutante que persiste a los menores de edad pasa la suite (confirmed).

**Verdict**: NEEDS_CHANGES

## High-level view

El cuerpo crudo se limita en dos lugares. El middleware rechaza con `413` solo cuando `Content-Length` declara más de 8.192 bytes. El conteo real ocurre en el handler de `POST /personas`, después de los chequeos de `Content-Type` y query y después de `await request.body()`, que lee todo lo recibido. Un cuerpo chunked o con `Content-Length` falso de 1 MiB se lee completo antes del `413`, y con `Content-Type` inválido o con `GET` responde `422` o `405` en lugar de `413`. Contradice `design.md` §3.2 (máximo 8.193 bytes consumidos, global antes de enrutar) y la precedencia de `requirements.md` §3.

El resto de la lógica sigue el contrato, salvo dos desvíos chicos: `Content-Type: application/json; charset="utf-8"` (parámetro entre comillas, sintácticamente válido) responde `422`, y el `405` sale sin encabezado `Allow`. Fuera del código de la app, Starlette relanza la excepción después de responder el `500`, así que Uvicorn la registrará con su mensaje y traceback; queda dentro de la deuda DEUDA-XS-01.

Las cinco propiedades corren sobre una app armada a mano en el test (no `crear_app`), con Hoy fijo en `2024-01-15` aunque el contrato pide Hoy entre 1950 y 2100. PROP-01 descarta el 29 % de los ejemplos con `assume` y casi nunca genera pasaportes con letras. PROP-02 hace dos Altas con DNI, sin pool ni modelo. PROP-03 repite la fórmula de producción. PROP-04 cubre dos de las ~15 familias de mutación. PROP-05 no captura logs y busca en el `409` datos que esa petición nunca envió.

En los tests concretos hay un unitario sin ninguna aserción, otros dos cuyo nombre promete una postcondición que no verifican, y seis integraciones con aserciones que aceptan cualquier resultado (`in [201, 422]`, `in [413, 422, 500]`). Las cláusulas REQ-01.6, REQ-01.11, REQ-01.12 y REQ-01.13 no tienen ningún test que pueda fallar.

<details>
<summary>Issues (18)</summary>

1. **Límite de cuerpo real fuera del middleware** — el router lee el cuerpo completo sin tope y el `413` pierde contra `422`/`405`; mover el conteo al middleware envolviendo `receive` y cortar al byte 8.193 (confirmed).
2. **Content-Type con parámetro entre comillas** — `charset="utf-8"` responde `422`; aceptar `quoted-string` en el valor del parámetro (RFC 9110 §5.6.6) (confirmed).
3. **`405` sin `Allow`** — el handler descarta los headers de la `HTTPException`; propagar `Allow: POST` (confirmed).
4. **Excepción relanzada al servidor ASGI** — Uvicorn registrará mensaje y traceback de cada `500`; registrar en DEUDA-XS-01 o silenciar `uvicorn.error` para excepciones ya manejadas (likely).
5. **I/O síncrono en endpoint `async`** — `servicio.ejecutar` bloquea el event loop; ejecutarlo con `run_in_threadpool` (confirmed).
6. **PBT fuera de `crear_app`** — `_crear_cliente_test` arma su propia FastAPI y su engine; usar `crear_app(Settings("sqlite://"), clock)` como pide `design.md` §4 (confirmed).
7. **PROP-01 estrecha y con descarte alto** — Hoy fijo, nacimientos 1950–2005, 29 % de `assume`, 1 pasaporte con letras de 265, sin verificar fila, claves exactas ni `str(UUID(id)) == id`; generar el Documento según el tipo y verificar la tabla (confirmed).
8. **PROP-02 sin modelo** — dos Altas DNI con el mismo número; implementar secuencias de 1 a 20 sobre un pool de 1 a 4 Documentos de ambos tipos con conteo final de filas y primera Alta conservada (confirmed).
9. **PROP-03 tautológica** — el oráculo es la fórmula de producción y Hoy es fijo; usar el oráculo `umbral(nac)` de `design.md`, Hoy en 1950–2100, nacimientos hasta 9999-12-31, `@example` de 29 de febrero, y contar filas en el `422` (confirmed).
10. **PROP-04 cubre dos familias** — solo `tipo_documento` (4 valores fijos) y clave extra; agregar el resto de las mutaciones, el marcador `MRK…`, la persona sembrada con conteo de filas, encabezados y la rama `413` (confirmed).
11. **PROP-05 sin logs y con verificación vacía** — no hay handler de logs, el `409` se revisa contra datos de otra petición y `numero_documento` nunca se busca; capturar `LogRecord` en el logger raíz y buscar los Datos de la petición que produjo el error en cuerpo y encabezados (confirmed).
12. **Tests unitarios sin postcondición** — `test_alta_persona_confirma_una_sola_vez` no tiene `assert`; `..._error_revierte` y `..._error_no_persiste` no verifican `revertir` ni filas; agregar las postcondiciones o borrarlos (confirmed).
13. **Aserciones que aceptan cualquier resultado** — seis tests con `in [...]` o `or`, y dos cuyo nombre no coincide con lo que envían (Content-Type ausente, cuerpo sin `Content-Length`); fijar el status esperado y enviar la petición que el nombre describe (confirmed).
14. **REQ-01.6 sin evidencia** — ningún test cuenta filas tras un `422`; agregar conteo con persona sembrada (confirmed).
15. **REQ-01.11 y REQ-01.12 sin evidencia** — los tres tests marcados no fuerzan ningún `500`; forzar fallas en `agregar` y `confirmar` y la colisión de `id` con `uuid4` fijo, verificando cuerpo, `correlation_id`, filas y logs (confirmed).
16. **Casos concretos de `design.md` §4 ausentes** — precedencia, campo faltante, tipo equivocado, JSON inválido, blancos, `C*`, pasaporte inválido, email > 254, fecha imposible, `AP_DATABASE_URL` inválida, correlación canónica en todos los status; agregarlos (confirmed).
17. **Marcas de trazabilidad desalineadas** — marcas `req`/`prop` contra la matriz vieja, `pytestmark` PROP-01 en todo el módulo e integraciones sin marca; alinear con la matriz vigente de `design.md` (confirmed).
18. **REQ-01.13 sin prueba operacional** — no hay test que inspeccione el despliegue ni capture registros con marcadores; mantenerlo en DEUDA-XS-01, no bloquea (confirmed).

</details>

<details>
<summary>Details</summary>

### El límite de 8.192 bytes se aplica en el router, después de leer todo

`MiddlewareCorrelacion` solo mira `Content-Length`. Si el header falta o declara 8.192 o menos, la petición sigue hasta el handler, que valida `Content-Type` y query y recién después lee y mide:

```python
# presentation/router.py
body = await request.body()          # lee todos los chunks recibidos
if len(body) > _MAX_CUERPO:          # 413 recién acá
```

Lo comprobé con peticiones ASGI directas de 1 MiB en chunks (confirmed):

```text
POST /personas, chunked, Content-Type: application/json  -> 413, 1.048.576 bytes consumidos
POST /personas, Content-Length: 100 falso, 1 MiB real    -> 413, 1.048.576 bytes consumidos
POST /personas, chunked, Content-Type: text/plain        -> 422
GET  /personas, chunked                                   -> 405
```

Hay tres desvíos. La memoria por petición no tiene tope, aunque `design.md` §3.2 dice «consume como máximo 8.193 bytes». La precedencia de `requirements.md` §3 pone el `413` antes que `404`/`405`/`422`. Y `security-policies.md` §3.3 pide no leer cuerpos enormes. La rama del router además no está cubierta por ningún test: el test `test_cuerpo_sin_content_length_mayor_8192_responde_413` usa `json=`, y httpx envía `Content-Length`, así que el que responde es el middleware. Si se anula la rama (mutante M3 abajo), la suite sigue verde. La corrección natural es envolver `receive` en el middleware, acumular hasta 8.193 bytes y responder `413` ahí, para todas las rutas.

### Desvíos menores del contrato HTTP

`_validar_content_type` acepta parámetros `token=token` y nada más. `application/json; charset="utf-8"` es sintácticamente válido según RFC 9110 y `requirements.md` §1.1 dice que esos parámetros se ignoran, pero hoy responde `422` (confirmed, sondeado).

`handler_405` construye un ProblemDetails nuevo y pierde el `Allow: POST` que Starlette pone en la `HTTPException`; la respuesta sale sin `Allow` (confirmed). RFC 9110 lo exige en el `405`. `design.md` §3.2 menciona «`Allow: POST`» pegado al `413` en la lista de códigos, lo que parece un error de redacción, así que conviene que el Spec Architect confirme a qué status corresponde.

El endpoint es `async def` y llama a `servicio.ejecutar`, que hace `INSERT` y `COMMIT` síncronos sobre SQLite en el hilo del event loop (confirmed). Bajo carga concurrente, cada Alta bloquea a todas las demás peticiones mientras dura su I/O. El endpoint necesita `await request.body()`, así que no puede pasar a `def`; la salida es `await run_in_threadpool(servicio.ejecutar, datos)`.

### Fallas inesperadas: el `500` de la app cumple y el servidor ASGI relanza

Las sondas con `confirmar` lanzando `OperationalError` y con colisión forzada de `id` no muestran defectos dentro de la app. Fuera de ella, `ServerErrorMiddleware` de Starlette 1.10 siempre relanza la excepción después de enviar la respuesta («We always continue to raise the exception», `starlette/middleware/errors.py:183`). Bajo Uvicorn eso termina en `uvicorn.error` con «Exception in ASGI application», mensaje y traceback (likely, no lo ejecuté con Uvicorn). Con `hide_parameters=True` los parámetros SQL no aparecen, pero el mensaje sí, y `design.md` §5 promete que el `500` se registra sin mensaje ni traceback. Encaja en DEUDA-XS-01; conviene registrarlo ahí.

### Las propiedades PBT no implementan lo que `design.md` §4 declara

Todas las propiedades usan `_crear_cliente_test()`, que arma una `FastAPI` propia con su propio engine en lugar de `crear_app`, y ninguna le pasa un Hoy: siempre es `2024-01-15`. `st_hoy()` está definida y no se usa. Con eso, ninguna propiedad cubre el dominio temporal declarado (Hoy entre 1950-01-01 y 2100-12-31), y un cambio en la composición de `crear_app` (orden de middleware, handlers, engine con `hide_parameters`) no lo detectaría ninguna propiedad.

En PROP-01, `numero_documento` se genera con independencia del tipo y se filtra con `assume`. Hypothesis reportó 500 válidos y 208 inválidos con el perfil `gate`, un 29 % de descarte cuando `testing-tdd.md` §2 pone el máximo en 20 %. El alfabeto del pasaporte es `Lu`/`Nd` Unicode, y casi todo lo que sobrevive al `fullmatch` ASCII son números de DNI: en una muestra de 500 ejemplos, 1 de 265 pasaportes aceptados tenía una letra. `fecha_nacimiento` va de 1950 a 2005 en lugar de 1900 a Hoy menos 18. La propiedad no verifica el conjunto exacto de claves ni `str(UUID(id)) == id`, y no mira la tabla, así que REQ-01.1 («persistir exactamente una Persona nueva con los valores recibidos») no tiene evidencia PBT.

PROP-02 hace exactamente dos Altas DNI con el mismo número y verifica `201` y luego `409`. No hay secuencia de 1 a 20 Altas, ni pool de 1 a 4 Documentos, ni modelo, ni PASAPORTE, ni pares de igual número con distinto tipo, ni conteo final de filas, ni verificación de que la fila conserva la primera Alta.

PROP-03 calcula lo esperado así:

```python
edad = hoy.year - fecha_nacimiento.year
if (hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day):
    edad -= 1
```

Es la fórmula de `exigir_mayoria_de_edad` copiada línea por línea, cuando `design.md` exige el oráculo `umbral(nac)` y aclara que «no usa la fórmula de Edad de producción». `testing-tdd.md` §2 lo prohíbe. Además, con Hoy fijo en 15 de enero, la frontera del 29 de febrero no se puede ejercitar, el rango de nacimientos va de 1924 a 2024 en lugar de 1900 a 9999 y faltan los `@example` de 29 de febrero y de `9999-12-31`. El `pytest.skip` para años anteriores a 1900 nunca se alcanza con ese rango. Tampoco cuenta filas en la rama `422`.

PROP-04 tiene dos tests. El primero usa `st.one_of` de cuatro `st.just` y Hypothesis lo agotó en 4 ejemplos, así que en la práctica es un test parametrizado. El segundo genera claves extra y comprueba que `"valor_secreto"` no aparezca, pero no verifica que la clave extra tampoco aparezca, cuando REQ-01.7 cubre «valores ni claves». No hay marcador `MRK…`, ni Persona sembrada con conteo de filas, ni chequeo de encabezados. Faltan todas las demás familias: campo ausente, tipo equivocado, string vacío, solo blancos o largo, caracteres `C*`, `numero_documento` y `fecha_nacimiento` inválidos, email inválido o largo, cuerpo que no es objeto o no es JSON, claves repetidas, `Content-Type`, query y la rama `413`.

PROP-05 se llama «no aparecen en logs ni errores» y no instala ningún handler de logs. En el caso `409`, la segunda petición envía `"Otro"`/`"Nombre"`, y el test busca en esa respuesta el nombre, apellido y email de la primera Alta. Un `409` que reflejara los datos de su propia petición pasaría. `numero_documento`, el único dato compartido entre las dos peticiones, no se busca, y los encabezados no se revisan. En el caso de menor de edad, la comparación es `nombre_menor != valor` por igualdad exacta contra cada campo, así que un `detail` como `"Juan no es mayor"` pasaría. Faltan las variantes inválida y `413`, y la inspección de configuración de los loggers `alta_personas.*`.

### Mutantes que sobreviven a la suite completa

Para medir si los tests pueden fallar, apliqué 12 mutaciones de a una sobre una copia del código y corrí `tests/unit`, `tests/integration` y `tests/properties` completos (perfil `dev`). La línea base da 82 passed. Solo M10 hizo fallar algún test:

```text
M1  nombre/apellido acepta caracteres C*                     sobrevive
M2  nombre/apellido acepta solo blancos                      sobrevive
M3  sin 413 por tamaño real en el router                     sobrevive
M4  log INFO con numero_documento y nombre en extra          sobrevive
M5  409 con header X-Doc = numero_documento                  sobrevive
M6  500 con code "X" en lugar de ERROR_INTERNO               sobrevive
M7  AltaPersona no llama a revertir()                        sobrevive
M8  email sin límite de 254 code points                      sobrevive
M9  PASAPORTE acepta minúsculas                              sobrevive
M10 Mayoría de edad a los 17                                 4 failed
M11 Content-Type ausente aceptado                            sobrevive
M12 commit antes de validar edad (menor persiste + 422)      sobrevive
```

M4 y M5 son fugas de Datos de la Persona a logs y encabezados de error (REQ-01.8 y REQ-01.10) que la suite no detecta. M12 persiste a un menor de edad y devuelve `422`, una violación directa de REQ-01.6, y nada falla. M7 sobrevive en parte porque `session.close()` también hace rollback, pero el test unitario que dice verificar `revertir` tampoco lo detecta.

### Tests concretos vacíos o que aceptan cualquier resultado

En `tests/unit/test_alta_persona_servicio.py`, `test_alta_persona_confirma_una_sola_vez` no tiene ninguna aserción; el comentario reconoce que «si no hay error, pasó». `test_alta_persona_error_revierte` solo comprueba que el `RuntimeError` se propaga, sin mirar `revertir`. `test_alta_persona_error_no_persiste` termina con «verificado implícitamente por el rollback» y no cuenta filas. Los tests de `TipoDocumento`, `Documento`, los campos de `Persona` y los atributos de las clases de error verifican asignaciones de dataclass y constantes; no fallan por ningún cambio de comportamiento.

En integración, estos tests aceptan cualquier resultado o no envían la petición que su nombre describe:

```text
test_content_type_ausente_responde_422         envía Content-Type (httpx con json=), acepta 201 o 422
test_cuerpo_exacto_8192_bytes_responde_201      nombre de ~7.900 caracteres, siempre 422, acepta 201 o 422
test_cuerpo_mayor_8192_bytes_responde_413_o_500 acepta 413, 422 o 500
test_crear_app_lifespan_crea_tablas             acepta 201 o 422
test_404_no_refleja_query_ni_headers            acepta 404 o 422
test_413_emite_log                              pasa con cualquier línea "Petición procesada"
test_cuerpo_sin_content_length_mayor_8192_...   httpx envía Content-Length, prueba el otro camino
```

`TestLogsSinDatos` usa un `StreamHandler` con el formato por defecto, que solo imprime el mensaje; los atributos `extra` del `LogRecord` no se inspeccionan (por eso M4 sobrevive). El fixture `app` de `test_persona_alta_api.py` reemplaza `app.state.engine` y `app.state.sessionmaker` por los suyos, así que esos tests tampoco ejercitan `crear_engine` ni `crear_sessionmaker`. Los tests de `test_cr_findings.py` sí usan `crear_app` con `TestClient` y son la evidencia más sólida de la suite, junto con `test_duplicado_conserva_primera_fila`, que sí verifica la fila original.

### Cláusulas sin un test que pueda fallar

REQ-01.6 no tiene ningún test que cuente filas después de un `422`; el único test marcado con REQ-01.6 (PROP-04) no consulta la base. REQ-01.11 y REQ-01.12 tienen tres tests marcados (`test_500_emite_log_con_correlation_id`, `test_handler_500_registra_error`, `test_integrity_error_ajeno_a_documento_es_500`) y ninguno provoca un `500`: los dos primeros hacen un Alta válida y el tercero termina sin aserción después del primer `201`. La cobertura lo confirma: `problem.py` 89–98 (`handler_500`) y `correlation.py` 68–81 (rama de excepción del middleware) no se ejecutan en ningún test. Mis sondas muestran que el comportamiento es correcto hoy, pero nada lo protege (M6).

De la lista de `design.md` §4 «Verificación de las cláusulas fuera de las propiedades» faltan además: la precedencia (Entrada inválida y duplicado a la vez, menor y duplicado a la vez), campo obligatorio ausente, tipo JSON equivocado, JSON sintácticamente inválido, nombres solo blancos o con `C*`, pasaporte inválido, email de más de 254, fecha imposible (`2023-02-29`), `AP_DATABASE_URL` inválida con y sin prefijo `sqlite:` (`db.py` 41 y 56–57 sin cubrir), la revisión de la fila guardada por cada tipo con y sin email, y `X-Correlation-ID` canónico e igual al del cuerpo en `201`, `404`, `405`, `409`, `413`, `422` y `500`. REQ-01.13 no tiene prueba operacional; el manifiesto la registra como DEUDA-XS-01, así que no la cuento como bloqueante.

### Trazabilidad y cambios ajenos al Alta

Las marcas siguen la matriz vieja que la auditoría final ya señaló como inconsistente: PROP-02 marca REQ-01.2, PROP-03 marca REQ-01.1 y REQ-01.3, y los tests unitarios de menor de edad marcan REQ-01.3, cuando la matriz vigente de `design.md` traza PROP-02 a REQ-01.3/.4, PROP-03 a REQ-01.5/.6 y la Mayoría de edad a REQ-01.5. El `pytestmark = prop("FEAT-000:PROP-01")` de módulo agrega PROP-01 a todos los tests del archivo. Varios tests de integración (`404`, `405`, correlación, pasaporte, CR-01, CR-03, CR-14) no tienen marca `req`.

La rama incluye además tooling del framework que no es parte del Alta: `scripts/sfgf/xs_audit_scope.py`, `open_spec_version.py`, cambios a `registrar_auditoria_spec.py`, `tests/unit/test_xs_audit_scope.py` y `docs/sfgf-xs-audit-policy.md`. No los revisé.

</details>

<details>
<summary>File map</summary>

- `src/alta_personas/app.py`: `crear_app` con engine, sessionmaker y clock en `app.state`, `create_all` en lifespan, docs apagadas, `redirect_slashes=False`.
- `src/alta_personas/main.py`: punto de entrada con `Settings.desde_entorno()`.
- `src/alta_personas/wiring.py`: sesión por request y `AltaPersona`.
- `src/alta_personas/tables.py`: registra `tabla_personas`.
- `src/alta_personas/shared/kernel.py`: `Clock`, `RelojSistema`, `AppError`.
- `src/alta_personas/shared/settings.py`: `Settings` con `database_url: SecretStr`, `ConfiguracionInvalida`.
- `src/alta_personas/shared/db.py`: `crear_engine` (solo `sqlite:`, `hide_parameters`, `StaticPool` para `sqlite://`) y `crear_sessionmaker`.
- `src/alta_personas/shared/web/correlation.py`: correlation_id, `413` por `Content-Length` declarado, log por petición.
- `src/alta_personas/shared/web/problem.py`: ProblemDetails y handlers de `AppError`, `404`, `405`, `500`.
- `src/alta_personas/modules/personas/domain/persona.py`: `TipoDocumento`, `Documento`, `Persona`, errores y `exigir_mayoria_de_edad`.
- `src/alta_personas/modules/personas/domain/ports.py`: `RepositorioPersonas`.
- `src/alta_personas/modules/personas/application/alta_persona.py`: caso de uso con un solo commit y `revertir`.
- `src/alta_personas/modules/personas/application/dto.py`: `DatosAlta` y `PersonaDTO`.
- `src/alta_personas/modules/personas/infrastructure/tabla_personas.py`: tabla con `uq_personas_documento`.
- `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py`: insert, traducción del `IntegrityError` del Documento.
- `src/alta_personas/modules/personas/presentation/schemas.py`: `EntradaAltaPersona` estricta.
- `src/alta_personas/modules/personas/presentation/router.py`: `POST /personas`, `Content-Type`, query, `413` real, parser sin duplicados.
- `tests/properties/test_persona_alta_pbt.py`: PROP-01 a PROP-05.
- `tests/unit/test_persona_dominio.py`, `tests/unit/test_alta_persona_servicio.py`: dominio y caso de uso.
- `tests/integration/test_persona_alta_api.py`, `tests/integration/test_cr_findings.py`: API completa.
- `docs/uvicorn-command.md`: comando Uvicorn con `--no-access-log`.
- `pyproject.toml`, `uv.lock`: `omit = []` de cobertura, dependencias.
- `scripts/sfgf/*`, `tests/unit/test_xs_audit_scope.py`, `docs/sfgf-*.md`, `.kiro/**`: tooling y documentos del framework, fuera de esta revisión.

Diff completo: `git diff main` en `feat/FEAT-000-persona-alta`.

</details>
