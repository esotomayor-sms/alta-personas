Veredicto: REVISE

# Límite de cuerpo HTTP antes del buffering

La composición usa el flujo `presentation → wiring → application → domain port → infrastructure`. Sin embargo, el límite de 8 KB solo se aplica de forma temprana cuando el cliente declara `Content-Length`; una carga transferida por streaming sin ese encabezado se acumula completa antes de que se devuelva el `413`. Esto contradice la política que exige evaluar el límite de tamaño sin leer cuerpos enormes.

Watch for: **confirmado** — una solicitud sin `Content-Length` puede hacer que el proceso bufferice un cuerpo arbitrariamente grande antes de rechazarla con `413`, con riesgo de agotamiento de memoria.

**Veredicto**: REVISE

## High-level view

El diseño de capas usa el flujo `presentation → wiring → application → domain port → infrastructure`, sin dependencias inversas observadas. La validación del cuerpo divide el control en dos puntos: el middleware rechaza por `Content-Length` y el router valida el tamaño real. El segundo punto usa `await request.body()`, por lo que no conserva el límite de recursos cuando el tamaño no se anuncia de antemano.

<details>
<summary>Issues (1)</summary>

1. **Límite de cuerpo después del buffering** — **confirmado**: aplicar el límite mientras se consume el stream ASGI, o configurarlo en el servidor/proxy antes de que Starlette materialice el cuerpo. Agregar una prueba con transferencia por chunks y sin `Content-Length` que compruebe que el rechazo ocurre al cruzar 8 KB sin consumir el resto.

</details>

<details>
<summary>Details</summary>

### Cuerpo sin `Content-Length` queda sin límite de recursos

**Confirmado.** `MiddlewareCorrelacion.dispatch` solo rechaza temprano cuando `Content-Length` es un entero mayor que 8192. Si el encabezado no existe, la solicitud llega al router. Allí `alta_persona` llama a `await request.body()` y recién después compara `len(body)` contra `_MAX_CUERPO`. `Request.body()` reúne todos los chunks disponibles antes de que se ejecute esa comparación.

Una ejecución ASGI controlada confirmó el recorrido: una solicitud `POST /personas` sin `Content-Length`, con un primer chunk de 9000 bytes marcado como `more_body=True`, produjo `413` solo después de dos invocaciones a `receive()`. El segundo `receive()` no sería necesario si el límite se aplicara al primer chunk que ya excede 8 KB. Un cliente puede mantener el stream abierto o seguir enviando datos, haciendo que el proceso reserve memoria hasta que finalice la carga.

El control debe moverse a un middleware ASGI que cuente los bytes de cada evento `http.request` y corte la recepción apenas supera 8192, preservando el `correlation_id` y el `ProblemDetails` de 413. Como alternativa de defensa en profundidad, el límite debe imponerse en el proxy o el servidor ASGI que recibe la conexión. La prueba actual sin `Content-Length` solo verifica el código de respuesta tras enviar el cuerpo completo; no verifica que la aplicación deje de leer al rebasar el límite.

</details>

<details>
<summary>File map</summary>

- `src/alta_personas/shared/web/correlation.py` — límite temprano basado en `Content-Length` y correlación de solicitudes.
- `src/alta_personas/modules/personas/presentation/router.py` — lectura completa del cuerpo y rechazo tardío por tamaño real.
- `src/alta_personas/wiring.py` y `src/alta_personas/modules/personas/{domain,application,infrastructure,presentation}/` — flujo de dependencias revisado contra `structure.md`.
- `tests/integration/test_cr_findings.py` — cobertura actual del cuerpo sin `Content-Length`.

Diff completo: `git diff main -- src tests pyproject.toml`.

</details>
