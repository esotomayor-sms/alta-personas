# Informe de auditoría independiente de especificación — FEAT-000

## Resumen

Se revisaron íntegramente `requirements.md`, `design.md`, `checklist-transversal.md` y todas las políticas de `.kiro/steering/`. La especificación define de forma suficiente el alcance sin autenticación, autorización por objeto e idempotencia, y cierra las definiciones de longitud, blancos, identificadores canónicos y fuente de «Hoy». También declara una precedencia para la operación y un formato uniforme de errores, incluido `500`.

Se encontraron **7 hallazgos**. El bloqueo principal es una contradicción observable sobre `Content-Length` sintácticamente inválido: requisitos lo deja fuera de contrato, mientras que diseño y pruebas le exigen `413`. Hay además debilidades de propiedades, trazabilidad y recuperación transaccional que deben resolverse antes de la firma.

## Evidencia de recorrido y controles transversales

### Precedencia declarada

| Operación / ámbito | Regla que gana | Código | Orden declarado |
|---|---|---:|---:|
| Cualquier petición que alcance el middleware | Cuerpo crudo mayor de 8.192 bytes | 413 | 1, global, antes de enrutar |
| Ruta inexistente o método no permitido | Ruta o método | 404 / 405 | 2 |
| `POST /personas` enrutable | Forma de cuerpo, `Content-Type`, query, claves repetidas y esquema | 422 `ENTRADA_INVALIDA` | 3 |
| `POST /personas` con forma válida | Mayoría de edad | 422 `ENTRADA_INVALIDA` | 4 |
| `POST /personas` válido y mayor de edad | Documento existente | 409 `DOCUMENTO_DUPLICADO` | 5 |
| `POST /personas` válido sin duplicado | Alta | 201 | 6 |
| Fallo inesperado de infraestructura | Error interno y reversión | 500 `ERROR_INTERNO` | Excepcional; no integrado numéricamente en la cascada |

La tabla procede de `requirements.md` §3, línea 63. El diseño declara pruebas para los solapamientos forma+duplicado y menor+duplicado (`design.md`, línea 142). Autenticación, roles, BOLA e idempotencia están excluidos expresamente en `requirements.md` §1; no hay lectura ni recursos de terceros, por lo que no hay propietario que derivar de un token. La concurrencia de dos Altas del mismo Documento también está excluida de forma expresa; la restricción `UNIQUE` queda como defensa en profundidad.

El único vacío de simultaneidad encontrado es el encabezado `Content-Length` sintácticamente inválido: no llega de manera fiable a la aplicación según requisitos, pero el diseño lo incorpora a la familia que debe dar `413` (hallazgo 1).

### Revisión de requisitos y propiedades

- `REQ-01.1` a `REQ-01.10` usan disparadores y resultados observables separados para Alta, duplicado, entrada inválida y protección de datos. Las definiciones de entrada cubren tipos estrictos, campos extra, query desconocida, formato, tamaños, duplicados JSON y límite de cuerpo.
- `PROP-01`, `PROP-02` y `PROP-03` expresan invariantes sobre espacios de entradas y no meros ejemplos. `PROP-03` usa un oráculo independiente para la edad. Sus estrategias cubren los dominios que enuncian.
- `PROP-04` y `PROP-05` contienen las carencias indicadas en los hallazgos 1, 2 y 7. La política `testing-tdd.md`, líneas 14 a 18 y 32, exige tanto estrategias que cubran el dominio declarado como una prueba para cada cláusula.
- `ProblemDetails` y la protección de datos están definidos para `404`, `405` y `500`; la configuración usa `SecretStr`, `hide_parameters=True` y errores fijos. No se identificó una carencia adicional en secretos, datos sensibles, SQL, hora actual, blancos o forma canónica del Documento.

## Hallazgos

- **severidad:** CRITICAL
  **cláusula o propiedad afectada:** Definición «Límite del cuerpo» de `requirements.md` §1.1, `design.md` §4 `PROP-04` y verificación concreta de §4.
  **qué dice el texto:** `requirements.md`, línea 33, deja fuera del contrato los errores de protocolo que ASGI rechaza antes de crear la petición, incluido un `Content-Length` sintácticamente inválido. En cambio, `design.md`, línea 136, exige que los cuerpos de más de 8.192 bytes con `Content-Length` «ausente, falso o no válido» respondan `413`; la línea 142 vuelve a exigir casos «no válido». El mismo estímulo queda simultáneamente sin respuesta contractual y con una respuesta `413` obligatoria.
  **cómo corregirlo:** Elegir un solo contrato. Dado que ASGI puede rechazar el encabezado antes de crear `Request`, excluir los `Content-Length` sintácticamente inválidos de `PROP-04` y de las pruebas de API, y limitar el `413` a encabezado ausente o a un valor decimal válido pero engañoso/no mayor que el límite. Si se desea exigir `413` para sintaxis inválida, declarar un servidor o capa previa que garantice entregar esa petición a la app y eliminar la exclusión de requisitos.

- **severidad:** HIGH
  **cláusula o propiedad afectada:** `design.md` §4, `PROP-04`, estrategia «tipo equivocado».
  **qué dice el texto:** La estrategia afirma generar para «cada una de las seis claves permitidas» tipos equivocados que incluyen `null` (línea 136), pero `requirements.md` §1.1 permite explícitamente que `email` sea `null`. Por tanto, mutar una Entrada válida a `email: null` no produce una Entrada inválida y puede responder `201`, aunque el enunciado universal de `PROP-04` exige `422`.
  **cómo corregirlo:** Separar estrategias por campo. Para `email`, generar como tipos inválidos únicamente número, flotante, booleano, lista y objeto, y reservar `null` como caso válido de `PROP-01`. Mantener `null` entre los tipos inválidos solo para los cinco campos obligatorios de tipo string.

- **severidad:** HIGH
  **cláusula o propiedad afectada:** Regla de falla inesperada de `requirements.md` §3, línea 63.
  **qué dice el texto:** La oración «Una falla inesperada ... responde `500 ERROR_INTERNO` sin dejar nada persistido» combina dos resultados verificables, pero no es un criterio EARS identificado. Además, `requirements.md`, línea 62, atribuye los controles de PII a `REQ-01.4` y `REQ-01.3`, que realmente tratan el duplicado (líneas 51 y 52), no el `500`. El diseño planea pruebas de `500` bajo la etiqueta errónea `REQ-01.4` (línea 143). Esto deja el contrato de error interno y reversión sin trazabilidad normativa atómica.
  **cómo corregirlo:** Crear dos criterios EARS con identificadores propios: uno para que una falla inesperada después de comenzar el caso de uso responda `500 ERROR_INTERNO` con ProblemDetails seguro y correlación, y otro para que no persista ningún cambio. Asociar explícitamente sus pruebas de `agregar` y `confirmar` fallidos a esos identificadores.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** Trazabilidad de `requirements.md` §3 y §4; tabla de propiedades y mapa de impacto de `design.md` §§2 y 4.
  **qué dice el texto:** Las referencias de requisitos son inconsistentes entre sí. Por ejemplo, requisitos línea 62 asigna PII/no reflexión a `REQ-01.4`/`REQ-01.3`, aunque los requisitos pertinentes son `REQ-01.7` a `REQ-01.10` (líneas 55 a 58). Las filas de `PROP-03`, `PROP-04` y `PROP-05` citan `REQ-01.1` a `REQ-01.4` (líneas 135 a 137), mientras la sección final de trazabilidad asigna correctamente `REQ-01.5` a `REQ-01.10` a esas propiedades (línea 168). Las aclaraciones `CLR-01`, `CLR-02` y `CLR-05` también remiten a `REQ-01.3` pese a describir validación/422 (líneas 70, 71 y 74).
  **cómo corregirlo:** Normalizar todas las matrices, aclaraciones y encabezados de prueba con una única asignación: duplicado a `REQ-01.3`/`REQ-01.4`; entrada inválida a `REQ-01.5`/`REQ-01.6`/`REQ-01.7`; y datos en logs, cuerpos y headers de error a `REQ-01.8`/`REQ-01.9`/`REQ-01.10`. Verificar que cada marca `pytest.mark.req` futura siga esa matriz.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** `design.md` §3.1, límite transaccional de `RepositorioPersonasSQL` y `AltaPersona.ejecutar`.
  **qué dice el texto:** La línea 110 indica que `RepositorioPersonasSQL.agregar` hace `rollback` ante todo `IntegrityError`. La línea 111 exige que `AltaPersona.ejecutar`, ante cualquier excepción de `agregar` o `confirmar`, llame exactamente una vez a `repositorio.revertir()`, que delega a otro `Session.rollback()`. Un `IntegrityError` de `flush` activa ambos rollbacks, de modo que no hay un límite transaccional único ni una única responsabilidad de recuperación.
  **cómo corregirlo:** Hacer que el repositorio inspeccione y traduzca el `IntegrityError` sin cerrar la transacción, y que `AltaPersona.ejecutar` sea el único lugar que invoque `revertir()` en la ruta de excepción. Añadir a la verificación una aserción con un repositorio espía para el caso de duplicado y para fallas de `commit`, confirmando una sola reversión por Alta fallida.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** `design.md` §3.2, listado «Códigos de respuesta».
  **qué dice el texto:** El listado de línea 122 enumera `201`, `404`, `405`, `409`, `422` y `500`, pero omite `413`. Sin embargo, el límite de cuerpo de `requirements.md` §1.1 (línea 33), la precedencia (línea 63), `PROP-04` (línea 136) y el catálogo de errores del diseño sí definen `413 CUERPO_DEMASIADO_GRANDE`. El contrato de API presenta un catálogo incompleto.
  **cómo corregirlo:** Añadir `413 Payload Too Large`/`Content Too Large`, según la denominación HTTP elegida para el contrato, con `code = CUERPO_DEMASIADO_GRANDE`, al listado de códigos de §3.2 y mantener la misma denominación en OpenAPI y pruebas.

- **severidad:** HIGH
  **cláusula o propiedad afectada:** `REQ-01.8`, `REQ-01.9` y `REQ-01.10`; `design.md` §4, `PROP-05` y verificación concreta.
  **qué dice el texto:** Los requisitos exigen excluir Datos de la Persona de *todo* log, cuerpo y encabezado de error (líneas 56 a 58). `PROP-05` cubre logs de Altas válidas, duplicadas, menores e inválidas `422`, y las respuestas `409`/`422` (línea 137). La verificación concreta cubre marcadores para `500`, `404` y `405` (línea 143). Para la respuesta `413`, `PROP-04` solo comprueba cuerpo, encabezados y ausencia de mutación, no logs (línea 136). Por lo tanto, no hay una propiedad ni verificación declarada que pruebe que una petición rechazada por tamaño no filtre Datos de la Persona en el log de una petición.
  **cómo corregirlo:** Incorporar a `PROP-05`, o declarar una prueba concreta vinculada a `REQ-01.8` a `REQ-01.10`, un cuerpo de más de 8.192 bytes que contenga marcadores en todos los Datos de la Persona. Capturar el `LogRecord` del middleware y comprobar que los marcadores no aparecen en mensaje, argumentos ni atributos extra, además de conservar las comprobaciones de cuerpo y encabezados de `413`.

## Conclusiones y recomendaciones

No se detectaron faltas adicionales de cierre para acceso por objeto, idempotencia, query desconocida, secretos por entorno, SQL parametrizado, formato seguro de errores, límite real de cuerpo, definiciones de texto/blancos, identificadores canónicos ni fuente de tiempo. Esas áreas están cerradas por cláusulas o exclusiones explícitas.

Antes de firmar, resolver primero la contradicción de `Content-Length` y la atomicidad/trazabilidad del `500`; después corregir la estrategia de `PROP-04`, unificar la matriz de trazabilidad y definir una única responsabilidad de rollback. Finalmente, completar el catálogo de códigos y la evidencia de no filtración en `413`.

**Totales: CRITICAL 1, HIGH 3, MEDIUM 3, LOW 0.**
