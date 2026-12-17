Veredicto: REVISE

# Alta de Persona: separación de composición y límite efectivo de cuerpo

El Alta expone `POST /personas`, valida la entrada antes de crear la Persona y persiste por un repositorio SQL con una restricción única de Documento. La composición prevista existe en `wiring.py`, pero el router la reproduce e importa directamente el repositorio SQL, rompiendo la frontera de capas exigida. El límite de 8 KB solo confía en `Content-Length`; un cliente puede declarar un valor menor o inválido y hacer que el router lea un cuerpo mayor. **Watch for:** **confirmed**: corregir la dependencia `presentation → infrastructure` y aplicar el límite de cuerpo sobre los bytes recibidos, no solo sobre un encabezado controlado por el cliente.

**Verdict**: NEEDS_CHANGES

## High-level view

La arquitectura pretende que la composición de `AltaPersona` viva en `wiring.py`, dejando que presentación dependa del caso de uso. Sin embargo, el endpoint construye su propio repositorio SQL y sesión. Esa segunda ruta hace que la capa HTTP conozca la infraestructura y deja dos lugares que deben mantenerse idénticos.

El middleware conserva una vía rápida útil al rechazar un `Content-Length` mayor a 8 KB antes del endpoint. Esa comprobación no limita solicitudes con transferencia por streaming, longitud falsa o un encabezado inválido: el body completo llega a `request.body()` antes de cualquier medición real.

<details>
<summary>Issues (2)</summary>

1. **Composición duplicada dentro del router** — **confirmed**: `presentation/router.py` importa `RepositorioPersonasSQL` y crea la sesión, en contra de la regla de que presentación obtiene el servicio desde `wiring.py`. Eliminar el proveedor local y usar `wiring.obtener_alta_persona` como dependencia.
2. **Límite de 8 KB eludible por Content-Length** — **confirmed**: el middleware solo rechaza el encabezado y permite que un body de 8,212 bytes declarado como `Content-Length: 0` alcance el router, que respondió `422 ENTRADA_INVALIDA` en vez de `413`. Mantener la comprobación temprana y añadir un límite que cuente los bytes recibidos en el canal ASGI; cubrir longitudes ausentes, inválidas y falsas con pruebas de integración.

</details>

<details>
<summary>Details</summary>

## El router asume la composición de infraestructura

La regla de arquitectura establece que `presentation/` no importa `infrastructure/` y que obtiene servicios desde `wiring.py`. `src/alta_personas/modules/personas/presentation/router.py:17` importa `RepositorioPersonasSQL`; sus líneas 24–35 abren la sesión desde `app.state`, construyen ese repositorio y crean `AltaPersona`. `src/alta_personas/wiring.py:15–30` contiene ya la misma composición para ese caso de uso.

**confirmed**: además de incumplir la dirección de dependencias, la duplicación crea dos puntos de composición con el mismo ciclo de vida de sesión. Una modificación futura de transacciones, repositorio o dependencias podría cambiar un camino sin cambiar el otro. El router debe depender solo de `AltaPersona` y tomar el proveedor de `wiring.py`; `wiring.py` conserva la dependencia concreta de infraestructura que le corresponde como composition root.

## El control de tamaño no limita el stream real

`src/alta_personas/shared/web/correlation.py:30–46` convierte `Content-Length` y retorna `413` únicamente cuando ese valor supera 8 KB. Si el encabezado es inválido, se ignora; si declara una longitud menor que la real, no existe una segunda validación. Después, `src/alta_personas/modules/personas/presentation/router.py:78` materializa el body con `await request.body()`.

**confirmed**: se ejercitó la aplicación con un JSON de 8,212 bytes y los encabezados `Content-Type: application/json` y `Content-Length: 0`. La respuesta fue `422 ENTRADA_INVALIDA`, no `413 CUERPO_DEMASIADO_GRANDE`. Por tanto, el límite no protege el consumo de memoria ni mantiene el contrato de rechazo para una longitud no confiable. La corrección debe envolver `receive` en middleware ASGI para contabilizar cada fragmento y detener la solicitud al superar `LIMITE_CUERPO`, mientras que `Content-Length` se mantiene como rechazo anticipado.

## Cobertura disponible para la corrección

**confirmed**: la suite no detectó el body de tamaño real superior al límite cuando `Content-Length` es ausente, inválido o menor que el body; las pruebas de integración deben fijar esos tres casos como `413` antes de cerrar el hallazgo.

</details>

<details>
<summary>File map</summary>

- `src/alta_personas/modules/personas/presentation/router.py`: endpoint HTTP y composición local duplicada.
- `src/alta_personas/wiring.py`: composición prevista de servicio, repositorio y sesión por request.
- `src/alta_personas/shared/web/correlation.py`: correlación, logging y comprobación actual de tamaño basada en encabezado.

Diff completo de referencia: `git diff main -- src/alta_personas`.
</details>
