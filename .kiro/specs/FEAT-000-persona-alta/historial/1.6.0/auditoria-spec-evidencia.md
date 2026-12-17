# Informe de auditoría independiente de especificaciones — FEAT-000

## Resumen

Se recorrieron completos, en este orden, `requirements.md`, `design.md`, las seis políticas de `.kiro/steering/` y el `checklist-transversal.md` que `requirements.md` exige consultar antes de firmar. No se revisó código ni tests y su ausencia no se considera un hallazgo.

El contrato funcional cubre de forma explícita las exclusiones de autenticación, autorización por objeto e idempotencia para el ensayo. También define la mayor parte de la validación, el límite de cuerpo, los errores, la transacción y la tabla de precedencia de `POST /personas`. Sin embargo, hay una contradicción crítica en la propiedad de rechazos y problemas de especificación/ trazabilidad que impiden firmar el diseño tal como está.

## Evidencia del recorrido

### Cláusulas y definiciones revisadas

- **Alcance y exclusiones.** `requirements.md` §1 excluye de forma expresa autenticación, roles, BOLA e idempotencia; coincide con `product.md` §6 y con las excepciones de `security-policies.md` §2.1 y `tech.md` §3.1. No falta un contrato de propietario porque no existe acceso a recursos ni autenticación dentro del ensayo.
- **Entrada de Alta.** Los seis campos, tipos estrictos, largos, blancos, Unicode, forma canónica del Documento, fecha, email y claves extras están definidos en `requirements.md` §1.1, líneas 18-40. El tamaño corporal y las claves JSON repetidas también tienen resultado y código definidos en líneas 33 y 35. El problema pendiente es el contrato de `Content-Type` señalado en H-01.
- **Tiempo y mayoría de edad.** `requirements.md:30-32` define `Hoy`, la fórmula de edad y la regla del 29 de febrero. `design.md:107-108` conserva esa fuente de tiempo mediante `Clock`; `PROP-03` usa un oráculo independiente. El enunciado de esa propiedad no condiciona explícitamente los demás campos de la Entrada, como se detalla en H-04.
- **Errores y PII.** `requirements.md:41-43` exige ProblemDetails y correlación en toda respuesta; `design.md` §5 (líneas 147-165) concreta códigos, textos fijos y redacción. Los requisitos EARS `REQ-01.5` a `REQ-01.12` son atómicos respecto de su respuesta/no-mutación/redacción. Las referencias de trazabilidad que los nombran están desalineadas, según M-02 a M-10.
- **EARS.** `REQ-01.1` a `REQ-01.12` usan disparador y resultado observable. `REQ-01.13` mezcla dos controles operacionales y una exigencia de prueba, por lo que no es atómico ni completamente verificable (M-01 y H-03).
- **Diseño de persistencia y fallas.** `design.md:109-112` define la restricción `UNIQUE`, el `flush`, una sola confirmación y rollback ante cualquier excepción. La exclusión de desenlace contractual para carreras está expresamente declarada en `requirements.md:15` y `CLR-04` (línea 75), por lo que no se reporta la falta de una garantía concurrente como hallazgo.

### Tabla de precedencia por operación

| Operación | Regla | Código | Orden contractual |
|---|---|---:|---:|
| Cualquier petición que excede el límite corporal aplicable a `POST /personas` | Límite declarado o real de 8.192 bytes | 413 `CUERPO_DEMASIADO_GRANDE` | 1, antes de enrutar y procesar cuerpo |
| `POST /personas` con ruta inexistente / método no permitido | Existencia de ruta y método | 404 / 405 | 2 |
| `POST /personas` con cuerpo, `Content-Type` o query inválidos | Forma de la Entrada, condiciones 1-3 | 422 `ENTRADA_INVALIDA` | 3 |
| `POST /personas` con Persona menor de edad | Mayoría de edad | 422 `ENTRADA_INVALIDA` | 4 |
| `POST /personas` válido con Documento existente | Conflicto de Documento | 409 `DOCUMENTO_DUPLICADO` | 5 |
| `POST /personas` válido con Documento nuevo | Alta | 201 | 6 |
| Excepción no controlada después de iniciar el caso de uso | Error inesperado y rollback | 500 `ERROR_INTERNO` | Excepcional; después de iniciar el caso de uso |

**Citas:** `requirements.md:33-43,49-60,65`; `design.md:114-124,151-157`.

La tabla cierra la precedencia de autenticación y autorización mediante exclusiones explícitas. Idempotencia también está fuera de alcance de forma explícita. La precedencia de los códigos 413/404/405/422/409/201 está declarada. Permanece sin una secuencia implementable para asegurar la correlación en una respuesta 413, hallazgo H-02.

### Revisión de propiedades

| Propiedad | Invariante / estrategia | Resultado de auditoría |
|---|---|---|
| `PROP-01` | Invariante universal de Alta válida, respuesta, UUID, eco y fila persistida; estrategia cubre ambos tipos de Documento, sus largos, email y fechas declaradas. | Es una invariante, no un ejemplo. El vínculo de requisito está incompleto frente a lo que aserta, M-05. |
| `PROP-02` | Modelo de secuencia de Altas y pool de Documentos con repeticiones. | Es una invariante y la estrategia cubre el dominio declarado de secuencias 1..20/pool 1..4. Su vínculo EARS es incorrecto, M-06. |
| `PROP-03` | Oráculo independiente para el umbral de 18 años, con borde de 29 de febrero y fechas extremas. | Es una invariante y no repite la fórmula de producción. Falta declarar que los demás campos de la Entrada son válidos, H-04; los requisitos vinculados también son incorrectos, M-07. |
| `PROP-04` | Rechazo, no mutación y no reflexión para entradas inválidas y cuerpos grandes. | La estrategia incluye `null` como tipo erróneo sin exceptuar el `email`, que admite `null`; esto contradice el contrato, C-01. Su vínculo EARS también es incorrecto, M-08. |
| `PROP-05` | Ausencia de Datos de la Persona en logs y en errores; las entradas llevan marcadores y los logs se inspeccionan. | Es una invariante sobre familias de entrada, no un ejemplo. Su vínculo EARS es incorrecto, M-09. |

**Citas:** `design.md:129-144,167-171`; política de PBT y cobertura de estrategias en `.kiro/steering/testing-tdd.md:13-21`.

## Hallazgos

- **Severidad:** `CRITICAL`
  **Cláusula o propiedad afectada:** `PROP-04` — estrategia de tipos equivocados.
  **Qué dice el texto:** La propiedad exige `422` para toda Entrada inválida generada y su estrategia enumera como tipo equivocado `null` entre las mutaciones de los campos (`design.md:136`). Pero `email` acepta explícitamente `null` y lo equipara a ausencia (`requirements.md:27`), y `PROP-01` exige `201` cuando un email válido está ausente o es `null` (`design.md:133`). Para una Entrada adulta con los demás campos válidos y `email: null`, las condiciones se solapan y mandan resultados observables distintos, `201` y `422`.
  **Cómo corregirlo:** Separar las estrategias por campo. Excluir `null` de los tipos inválidos para `email`, y mantenerlo como inválido solo para los cinco campos obligatorios. Declarar explícitamente esa excepción en el enunciado y en la estrategia de `PROP-04`.

- **Severidad:** `HIGH`
  **Cláusula o propiedad afectada:** Definición de `Content-Type` y validación de header consumido.
  **Qué dice el texto:** El contrato acepta `application/json` y dice que se admiten parámetros “como `charset=utf-8`” (`requirements.md:38`), mientras que el diseño repite que se admiten parámetros (`design.md:115`). No define la gramática aceptada, si el tipo/subtipo se compara sin distinción de mayúsculas como HTTP, qué parámetros son válidos, ni un máximo para el valor y sus parámetros. `PROP-04` usa la frase igualmente indeterminada “parámetros admitidos” (`design.md:136`). Como `Content-Type` es un header consumido, quedan solicitudes que podrían recibir 201 o 422 sin una regla verificable, y sus parámetros no tienen longitud máxima.
  **Cómo corregirlo:** Definir un algoritmo de validación único: por ejemplo, parsear el media type conforme a HTTP, comparar `application/json` sin distinción de mayúsculas, aceptar solo parámetros sintácticamente válidos e ignorarlos, y fijar un máximo concreto para el valor del header. Añadir al generador los límites, mayúsculas y parámetros válidos/malformados.

- **Severidad:** `HIGH`
  **Cláusula o propiedad afectada:** Correlación de respuestas 413 / orden de middleware.
  **Qué dice el texto:** Toda respuesta debe llevar `X-Correlation-ID`, y todo ProblemDetails debe incluir el mismo identificador (`requirements.md:43`). El diagrama coloca el límite corporal antes de que el middleware entregue una petición “con `correlation_id`” a la presentación (`design.md:16-19`), y el diseño no fija el orden interno entre generar el identificador y el cortocircuito 413. Dado que el límite devuelve la respuesta antes de enrutar, el contrato no permite verificar que un 413 conserve la correlación obligatoria.
  **Cómo corregirlo:** Especificar el orden de middleware y el pseudoflujo: generar y asociar el UUID v4 antes de inspeccionar `Content-Length` o consumir bytes, y construir también el 413 con ese mismo identificador en header y ProblemDetails. Mantener el límite antes de la lectura/procesamiento del cuerpo, no antes de generar metadatos de petición.

- **Severidad:** `HIGH`
  **Cláusula o propiedad afectada:** `REQ-01.13` y contrato operacional de logs.
  **Qué dice el texto:** `REQ-01.13` exige iniciar el servidor ASGI con access log deshabilitado y que la telemetría externa esté “deshabilitada o redactada” (`requirements.md:84`). El diseño propone `--no-access-log` “o el ajuste equivalente” y una prueba operacional que “inspecciona la configuración de despliegue” (`design.md:170-171`), pero no identifica servidor, archivo, valor de configuración, telemetría posible ni criterio de redacción para “headers sensibles”. Además reconoce que el servidor de despliegue queda fuera del código de la Feature (`design.md:163`). La cláusula no tiene un artefacto ni un resultado operacional medible que permita comprobarla.
  **Cómo corregirlo:** Elegir un servidor ASGI y declarar el archivo/versionado de despliegue y el ajuste exacto que desactiva access logs. Inventariar la telemetría permitida o prohibirla sin alternativa; si se permite, definir qué headers son sensibles y el formato de redacción. Nombrar la prueba operacional y sus entradas/salidas verificables.

- **Severidad:** `HIGH`
  **Cláusula o propiedad afectada:** `PROP-03` — dominio de entrada.
  **Qué dice el texto:** El enunciado cuantifica “cualquier `fecha_nacimiento` válida por forma” y afirma que el Alta devuelve 201 si y solo si se alcanza el umbral (`design.md:135`). No declara que `nombre`, `apellido`, Documento, email, `Content-Type`, query y tamaño corporal son válidos. Con cualquiera de esos otros componentes inválido, un adulto debe recibir 422, no 201. La estrategia sólo especifica `Hoy` y `fecha_nacimiento`, por lo que tampoco documenta el resto de la Entrada con que se evalúa la propiedad.
  **Cómo corregirlo:** Cambiar el enunciado a “para cualquier Entrada cuyos demás componentes son válidos y cuyo único eje variable es `fecha_nacimiento`”, e indicar una estrategia base válida para esos campos. Mantener las variaciones de fecha y el oráculo independiente.

- **Severidad:** `MEDIUM`
  **Cláusula o propiedad afectada:** `REQ-01.13` — atomicidad.
  **Qué dice el texto:** Una sola cláusula ordena deshabilitar access logs, deshabilitar o redactar telemetría externa, y además exige una configuración y una prueba operacional (`requirements.md:84`). Son controles con condiciones, artefactos y resultados distintos; el fallo de uno no identifica qué parte de la cláusula incumple.
  **Cómo corregirlo:** Dividirla en una cláusula para access log, otra para telemetría y, si corresponde, criterios de verificación separados para cada una. Cada cláusula debe tener una condición y un resultado observable.

- **Severidad:** `MEDIUM`
  **Cláusula o propiedad afectada:** Trazabilidad NFR de privacidad en `requirements.md` §3.
  **Qué dice el texto:** El NFR afirma que exclusión de Datos de la Persona es `REQ-01.4` y que no reflejar entrada es `REQ-01.3` (`requirements.md:64`). En realidad `REQ-01.4` es no persistir un duplicado, `REQ-01.3` responde 409 al duplicado; privacidad de logs/cuerpos/headers está en `REQ-01.8` a `REQ-01.10`, y no reflexión de entrada en `REQ-01.7` (`requirements.md:51-58`).
  **Cómo corregirlo:** Sustituir las referencias por `REQ-01.7` para no reflexión y `REQ-01.8`–`REQ-01.10` para PII, o separar la afirmación según cuerpo, headers y logs.

- **Severidad:** `MEDIUM`
  **Cláusula o propiedad afectada:** Registro de clarificaciones `CLR-01`, `CLR-02` y `CLR-05`.
  **Qué dice el texto:** Las tres filas atribuyen decisiones de mayoría de edad o 422 sin reflexión a `REQ-01.3` (`requirements.md:72-76`), pero ese requisito trata únicamente el 409 de Documento duplicado. La mayoría de edad queda bajo Entrada inválida y `REQ-01.5`–`REQ-01.7`; la no reflexión concreta está en `REQ-01.7`.
  **Cómo corregirlo:** Corregir la columna “Cláusula EARS Actualizada”: `CLR-01` y `CLR-02` deben referenciar al menos `REQ-01.5`; `CLR-05`, `REQ-01.5` y `REQ-01.7`. Revisar asimismo `CLR-03` y `CLR-04` para que las referencias expresen la regla que realmente modifican, no la posición anterior a la atomización.

- **Severidad:** `MEDIUM`
  **Cláusula o propiedad afectada:** Mapa de impacto de componentes, §2 de `design.md`.
  **Qué dice el texto:** Varias filas trazan responsabilidades a identificadores que no las cubren. Por ejemplo, `kernel.py` y `settings.py` aparecen ligados a `REQ-01.3`/`.4` (`design.md:34-35`), aunque esas cláusulas son el 409 y la no-mutación del duplicado; el kernel incluye `PersonaMenorDeEdadError` y el manejo de ProblemDetails se relaciona también con `REQ-01.5`–`.12`. La fila de `problem.py` también cita `.2`, `.3`, `.4` pero omite las cláusulas explícitas de 422, 500 y redacción que implementa (`design.md:37`).
  **Cómo corregirlo:** Rehacer la columna “Requisitos EARS Cubiertos” desde las definiciones vigentes de `REQ-01.1`–`.13`, sin reutilizar los números previos a la división en cláusulas atómicas. Debe quedar posible ubicar cada implementación por su requisito real.

- **Severidad:** `MEDIUM`
  **Cláusula o propiedad afectada:** `PROP-01` — requisito EARS vinculado.
  **Qué dice el texto:** La tabla enlaza `PROP-01` sólo a `REQ-01.1` (`design.md:133`), aunque la propiedad afirma respuesta 201, las siete claves de respuesta y UUID v4, que son el contenido de `REQ-01.2` (`requirements.md:49-50`). La matriz posterior dice que la misma propiedad cubre `.1-.2` (`design.md:170`), dejando dos trazas incompatibles.
  **Cómo corregirlo:** En la fila de `PROP-01`, declarar `REQ-01.1, REQ-01.2` y conservar la misma relación en la matriz final.

- **Severidad:** `MEDIUM`
  **Cláusula o propiedad afectada:** `PROP-02` — requisito EARS vinculado.
  **Qué dice el texto:** La tabla enlaza la propiedad a `REQ-01.2` (`design.md:134`), pero su enunciado prueba el 409 `DOCUMENTO_DUPLICADO`, que no se crean filas adicionales y que se conserva la primera Alta. Esas obligaciones son `REQ-01.3` y `REQ-01.4` (`requirements.md:51-52`); la matriz final reconoce `.3-.4` (`design.md:170`).
  **Cómo corregirlo:** Reemplazar el vínculo de la fila por `REQ-01.3, REQ-01.4`.

- **Severidad:** `MEDIUM`
  **Cláusula o propiedad afectada:** `PROP-03` — requisito EARS vinculado.
  **Qué dice el texto:** La fila declara `REQ-01.1, REQ-01.3` (`design.md:135`), pero prueba el rechazo 422 y ausencia de filas de una Persona que no cumple mayoría. Esas obligaciones corresponden a Entrada inválida, `REQ-01.5` y `REQ-01.6`; la matriz final las asigna correctamente como `.5-.6` (`design.md:170`).
  **Cómo corregirlo:** Cambiar el vínculo de la fila por `REQ-01.5, REQ-01.6` y conservar `REQ-01.1` sólo si se amplía la propiedad para cubrir el caso adulto de una Entrada completa válida.

- **Severidad:** `MEDIUM`
  **Cláusula o propiedad afectada:** `PROP-04` — requisito EARS vinculado.
  **Qué dice el texto:** La fila enlaza `REQ-01.3, REQ-01.4` (`design.md:136`), que tratan un Documento duplicado, mientras aserta 422, no mutación y ausencia de valores/claves para Entrada inválida. Esas reglas están en `REQ-01.5`–`REQ-01.7`; la matriz final usa esa relación (`design.md:170`).
  **Cómo corregirlo:** Cambiar el vínculo de la fila por `REQ-01.5, REQ-01.6, REQ-01.7`.

- **Severidad:** `MEDIUM`
  **Cláusula o propiedad afectada:** `PROP-05` — requisito EARS vinculado.
  **Qué dice el texto:** La fila enlaza `REQ-01.4`, `.2` y `.3` (`design.md:137`), pero su invariante es la ausencia de Datos de la Persona en logs, cuerpos y headers de error. Esas garantías son `REQ-01.8`, `.9` y `.10`, como reconoce la matriz final (`design.md:170`).
  **Cómo corregirlo:** Cambiar el vínculo de la fila por `REQ-01.8, REQ-01.9, REQ-01.10`.

- **Severidad:** `MEDIUM`
  **Cláusula o propiedad afectada:** “Verificación de las cláusulas fuera de las propiedades”.
  **Qué dice el texto:** Los apartados de verificación están rotulados con requisitos que no corresponden a su contenido: el duplicado se etiqueta `REQ-01.2` (`design.md:141`), la validación/predecencia se etiqueta `.3` (`design.md:142`), y los 500, PII, arranque, 404 y 405 se etiquetan `.4` (`design.md:143`). Según `requirements.md:49-60`, esos son respectivamente `.3-.4`, `.5-.7`, `.8-.12` y la definición transversal de ProblemDetails/correlación.
  **Cómo corregirlo:** Reetiquetar cada bloque y, cuando cubra más de una cláusula, listar todos los identificadores. No usar el número de requisito como un proxy de la posición de una prueba.

- **Severidad:** `MEDIUM`
  **Cláusula o propiedad afectada:** Checklist transversal, “Calidad del contrato / Atomicidad”.
  **Qué dice el texto:** El checklist declara “10 cláusulas, cada una con una condición y un resultado” (`checklist-transversal.md:38`). El documento contiene trece criterios EARS, `REQ-01.1` a `REQ-01.13` (`requirements.md:49-60,84`). La autoevaluación no demuestra que haya revisado las tres cláusulas adicionales, incluida la operacional `REQ-01.13` que no es atómica.
  **Cómo corregirlo:** Actualizar el conteo a trece y registrar la revisión de cada identificador vigente. Tras dividir `REQ-01.13`, actualizar de nuevo el conteo y el resultado de atomicidad.

- **Severidad:** `LOW`
  **Cláusula o propiedad afectada:** Checklist transversal, “Antes de firmar”.
  **Qué dice el texto:** El checklist dice que falta “cerrar los `CLR` marcados «Propuesta» con el cliente” (`checklist-transversal.md:41`), pero el registro de clarificaciones declara todos los `CLR-01` a `CLR-05` como “Aceptada por el cliente” (`requirements.md:72-76`). No identifica qué decisión quedaría abierta.
  **Cómo corregirlo:** Eliminar la frase si no hay `CLR` propuesto, o identificar el `CLR` concreto y cambiar su estado en el registro de requisitos. Mantener sólo bloqueos reales de firma.

**Total: `CRITICAL` 1, `HIGH` 4, `MEDIUM` 11, `LOW` 1.**

## Conclusiones y recomendaciones

La especificación no está lista para firma. Primero debe corregirse C-01, porque hoy una misma entrada con `email: null` puede estar obligada a devolver 201 y 422. Después deben cerrarse los cuatro problemas HIGH: el contrato de `Content-Type`, la disponibilidad de correlación en 413, el contrato operacional de logging/telemetría y el dominio completo de `PROP-03`.

Antes de implementación conviene regenerar toda la trazabilidad desde el conjunto vigente de requisitos atómicos. La corrección debe alinear en una sola pasada: referencias NFR y CLR de `requirements.md`, mapa de impacto, columnas de requisitos de cada `PROP-XX`, bloque de verificación y checklist. No se recomienda implementar ni escribir tests hasta que esa matriz deje de asignar comportamiento de validación, duplicado, PII y fallas a números EARS distintos.

No se observaron hallazgos por ausencia de código o tests. Las exclusiones de acceso por objeto, idempotencia y garantía de carreras están explícitas para el ensayo; no requieren diseño adicional salvo que se eliminen esas exclusiones.
