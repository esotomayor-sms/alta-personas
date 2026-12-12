Veredicto: REVISE

# Alta de Personas: arranque, límites de entrada y observabilidad

En un proceso limpio, el lifespan crea una `metadata` vacía y el primer Alta válida falla con `500` porque la tabla se importa recién durante la petición. Los controles de cuerpo y observabilidad tampoco cumplen el cierre de seguridad requerido: un cuerpo transmitido sin `Content-Length` excede los 8 KB y se procesa, y FastAPI conserva telemetría nativa habilitada. El fallback de logging agrega además la ruta cruda de solicitudes no resueltas, por lo que una ruta que contenga una dirección de email entra en el registro.

Watch for: **confirmado** — el primer Alta de una instancia recién iniciada no puede persistir; **confirmado** — el límite de 8 KB se elude por transferencia sin `Content-Length`; **confirmado** — la telemetría nativa queda activa; **confirmado** — el fallback de ruta registra PII controlada por el cliente.

**Verdict**: NEEDS_CHANGES

## High-level view

El ensamblado por request preserva que presentación no importe infraestructura, pero la importación que registra `personas` en `metadata` no forma parte del arranque. La fixture de integración registra esa tabla antes de crear la aplicación, de modo que la prueba no representa un arranque limpio y oculta un fallo de topología entre el registro de tablas y el lifespan.

El límite de tamaño depende solo de la declaración `Content-Length`; la ruta luego materializa el cuerpo completo. Una transferencia por streaming sin esa cabecera supera el límite contractual, consume la memoria necesaria para almacenarla y termina en validación JSON, no en el rechazo temprano `413`.

FastAPI 0.166 configura trazas, métricas y logs nativos en `True` cuando `telemetry` se omite. Con un proveedor global o exportador configurado, esas rutas pueden observar paths, queries y excepciones fuera de la política de redacción; el logger propio también graba la ruta sin plantilla cuando el router no encuentra coincidencia.

<details>
<summary>Issues (5)</summary>

1. **Registro de tabla fuera del arranque** — **confirmado**: `metadata.create_all()` se ejecuta antes de importar `alta_personas.tables`; una instancia limpia responde `500` al primer Alta válida. Importar el registro de tablas antes del lifespan y agregar una prueba de arranque aislado.
2. **Límite de cuerpo eludible** — **confirmado**: sin `Content-Length`, un body de más de 8 KB se lee completo y devuelve `422`, no `413`. Contar bytes en el `receive` ASGI o imponer un límite equivalente antes de materializar el cuerpo.
3. **Telemetría nativa habilitada** — **confirmado**: `FastAPI(...)` omite `telemetry`, cuya configuración efectiva activa tracing, metrics, logs y operation spans. Deshabilitar explícitamente esos componentes en la fábrica de la aplicación.
4. **PII en rutas no resueltas** — **confirmado**: la ausencia de una ruta hace que el middleware registre `request.url.path` sin sanitización. Registrar solo una etiqueta fija para rutas no resueltas, nunca la ruta cruda.
5. **Cobertura que oculta los controles** — **confirmado**: la fixture precarga la tabla global y los tests de cuerpo aceptan `422` o `500` para una entrada sobredimensionada. Cubrir un arranque sin importaciones laterales, streaming sin `Content-Length`, telemetría deshabilitada y una ruta no resuelta con marcador PII.

</details>

<details>
<summary>Details</summary>

## El registro de `personas` no participa del lifespan

El hallazgo está **confirmado**. `app.py` invoca `metadata.create_all(engine)` en el lifespan, pero ni la fábrica ni el módulo `main` importan `alta_personas.tables`, que es el único módulo que registra `tabla_personas` en esa metadata. La importación de infraestructura ocurre después, al resolver la dependencia del primer `POST /personas`, cuando `wiring.py` construye `RepositorioPersonasSQL`.

Una ejecución en un intérprete nuevo con `crear_app(Settings(database_url="sqlite://"))` dejó la lista de tablas vacía durante el lifespan. El primer `POST /personas` con un payload válido devolvió `500 ERROR_INTERNO` por `sqlite3.OperationalError: no such table: personas`. Esto bloquea el comportamiento principal del Alta en una instancia de producción recién iniciada.

La fixture de integración importa `alta_personas.tables` y llama a `metadata.create_all(engine)` antes de crear la aplicación. Como `metadata` es global, esa preparación persiste para la prueba del lifespan y convierte la verificación posterior en una comprobación del estado de la suite, no del arranque de la aplicación. El registro debe cargarse explícitamente antes de `create_all`, por ejemplo importando el módulo de registro desde el punto de inicialización, y la prueba debe crear una aplicación en un proceso o estado de metadata aislado.

## El rechazo de 8 KB depende de una cabecera opcional

El hallazgo está **confirmado**. `MiddlewareCorrelacion` solo rechaza cuando puede convertir `Content-Length` y obtener un valor mayor que `8192`. Para las transferencias sin esa cabecera, `alta_persona` ejecuta `await request.body()` sin usar `_MAX_CUERPO`, por lo que acumula el contenido antes de intentar parsearlo.

La reproducción envió más de 9 KB como `AsyncByteStream`, con `Content-Type: application/json` y sin `Content-Length`. El resultado fue `422 ENTRADA_INVALIDA`, no `413 CUERPO_DEMASIADO_GRANDE`, demostrando que el límite no se aplicó al cuerpo real. La política exige evaluar el tamaño antes de procesar la solicitud; el límite debe contar los fragmentos ASGI y detener la recepción al superar 8 KB, conservando la respuesta `413` y el `X-Correlation-ID`.

## La configuración predeterminada de FastAPI habilita observabilidad nativa

El hallazgo está **confirmado**. La llamada a `FastAPI` no proporciona el argumento `telemetry`. En la versión resuelta, FastAPI 0.166 normaliza esa omisión como `tracing=True`, `metrics=True`, `logs=True` y `operation_spans=True`; los logs nativos pueden registrar errores con mensajes y stack traces cuando exista un proveedor configurado, y las trazas usan path y query de la solicitud.

La política de seguridad exige apagar la telemetría nativa para impedir que un proveedor o exportador de plataforma saltee las reglas de redacción de la Feature. La fábrica debe pasar una configuración explícita que deshabilite trazas, métricas, logs y operation spans, además de mantener `auto_configure=False`. Una prueba debe inspeccionar esa configuración para impedir que una actualización de FastAPI reactive esos valores.

## El fallback de logging conserva el path aportado por el cliente

El hallazgo está **confirmado**. `_obtener_path_template` usa la plantilla de ruta solo cuando el router resolvió una ruta. Para una solicitud sin coincidencia, devuelve `request.url.path`; el middleware agrega ese valor como `path_template` en el evento de log.

Una solicitud a `/persona-test@example.com` generó un registro `Petición procesada` con `path_template='/persona-test@example.com'`. El valor lo controla el cliente y puede contener un email u otro dato de Persona, contra la prohibición de registrar PII. Para rutas sin coincidencia debe usarse una etiqueta constante, como `"<unmatched>"`, y nunca un fragmento del path original.

## Las pruebas actuales no fijan los límites de seguridad ni el arranque aislado

El hallazgo está **confirmado**. La cobertura ejecutada pasó con 72 tests, pero la prueba del cuerpo sobredimensionado declara aceptables `413`, `422` y `500`, y solo hay una comprobación estricta de `413` cuando se falsifica `Content-Length`. Por tanto, el caso reproducido de streaming sobredimensionado sin cabecera no falla la suite.

Tampoco hay una prueba que inicie la fábrica con `metadata` sin tablas registradas, ni pruebas de la configuración de telemetría o del fallback de ruta para un marcador PII. Esas pruebas deben añadirse junto con los cambios, con aserciones exactas sobre `413`, la tabla creada al iniciar, telemetría deshabilitada y ausencia del marcador en los records de logging.

</details>

<details>
<summary>File map</summary>

- `src/alta_personas/app.py` — crea la metadata durante el lifespan sin cargar el registro de tablas y deja la telemetría con valores predeterminados.
- `src/alta_personas/tables.py` — concentra el registro de la tabla, pero no se importa durante el arranque.
- `src/alta_personas/shared/web/correlation.py` — aplica el límite declarado por cabecera y registra el fallback de path crudo.
- `src/alta_personas/modules/personas/presentation/router.py` — lee el cuerpo completo sin verificar su tamaño real.
- `tests/integration/test_persona_alta_api.py` — precarga la metadata y admite respuestas que no garantizan el rechazo `413`.

Full diff: `git diff main -- src/alta_personas tests pyproject.toml`.

</details>
