# Informe de auditoría independiente de especificaciones — FEAT-000

## Resumen

Se recorrieron en orden `requirements.md` §§1–5, sus cuatro cláusulas EARS (`REQ-01.1` a `REQ-01.4`), `design.md` §§1–5 y cada propiedad `PROP-01` a `PROP-05`, además de `checklist-transversal.md` y todas las políticas de `.kiro/steering/`. La ausencia de código y tests no se consideró un hallazgo. Se encontraron los problemas siguientes; autenticación, autorización por objeto, idempotencia y garantías de carreras están cerrados explícitamente como fuera de alcance para este ensayo.

## Evidencia y hallazgos

- **severidad:** HIGH
  **cláusula o propiedad afectada:** `requirements.md` §1.1, definición de Entrada de Alta; `checklist-transversal.md` §4
  **qué dice el texto:** La Entrada de Alta debe ser un objeto con exactamente las claves declaradas (`requirements.md:18`), pero el checklist reconoce expresamente que las claves JSON repetidas son una “deuda conocida” cuyo tratamiento no fija el contrato (`checklist-transversal.md:17`). Un objeto como `{"nombre":"A","nombre":"B",...}` puede ser aceptado con la semántica “último valor gana” del parser, rechazado o tratado de otra manera sin que la especificación el determine. Es una entrada simultáneamente compatible con las claves permitidas y ambigua en sus valores, por lo que la validación estricta no es verificable de forma única.
  **cómo corregirlo:** Añadir a §1.1 que un objeto JSON con cualquier clave repetida es Entrada inválida y responde `422 ENTRADA_INVALIDA`; exigir un parser o gancho que detecte duplicados antes de Pydantic, y cubrirlo en `PROP-04` y en la verificación concreta con marcadores tanto en la primera como en la segunda ocurrencia.

- **severidad:** HIGH
  **cláusula o propiedad afectada:** Precedencia de `POST /personas` y respuestas `404`/`405`: `requirements.md` §1.1 y §3; `design.md` §§1 y 3.2
  **qué dice el texto:** El límite de 8.192 bytes se define solo para `POST /personas` (`requirements.md:33`) y la tabla de precedencia también se limita expresamente a ese endpoint (`requirements.md:56`). Sin embargo, el diseño asigna la decisión a un middleware que limita el cuerpo antes de la presentación, sin acotar por ruta o método (`design.md:4, 38, 115`). Para, por ejemplo, `GET /personas` o una ruta inexistente con un cuerpo mayor que 8.192 bytes, no se define si gana `413` o el `405`/`404`; el checklist solo declara el orden, no el ámbito (`checklist-transversal.md:11-12`). Esto deja una combinación simultánea sin ganador definido.
  **cómo corregirlo:** Definir una tabla por clase de operación, incluidos método no admitido y ruta inexistente: o bien el middleware aplica el `413` globalmente antes de enrutar, o bien el límite solo se aplica a `POST /personas` y esas solicitudes devuelven `404`/`405` sin evaluar el cuerpo. Declarar el mismo alcance en requisitos y diseño, y añadir pruebas de cuerpo sobredimensionado para ambos casos.

- **severidad:** HIGH
  **cláusula o propiedad afectada:** Contrato `ProblemDetails`: `requirements.md` §1.1 y `design.md` §5
  **qué dice el texto:** El requisito exige que todo `ProblemDetails` contenga `title` (`requirements.md:41`). El diseño dice que `title` es fijo y el contrato de `AppError` lo expone (`design.md:60-62, 147`), pero el catálogo únicamente especifica `status`, `code` y `detail` para cada origen (`design.md:149-157`). No hay valor, formato ni regla de derivación de `title`, por lo que una parte observable de todas las respuestas de error queda indeterminada.
  **cómo corregirlo:** Completar la tabla de §5 con el `title` literal de cada código, o declarar una regla única y literal aplicable a todos. Hacer que las pruebas de cada respuesta de error comprueben el valor acordado junto con `type`, `status`, `detail`, `code` y `correlation_id`.

- **severidad:** HIGH
  **cláusula o propiedad afectada:** `PROP-04` y definición de `ProblemDetails`/correlación de `413`
  **qué dice el texto:** `PROP-04` verifica para cuerpos de más de 8.192 bytes solamente `code = CUERPO_DEMASIADO_GRANDE`, `status = 413` y ausencia del marcador en cuerpo y headers (`design.md:136`). La verificación de correlación enumera `201`, `404`, `405`, `409`, `422` y `500`, pero omite `413` (`design.md:144`). Por tanto no existe verificación declarada de que el `413`, que se produce antes de la presentación, use `application/problem+json`, contenga las seis claves obligatorias de ProblemDetails y lleve un `X-Correlation-ID` UUID v4 igual al del cuerpo, pese a que esos requisitos aplican a toda respuesta de error (`requirements.md:41-42`).
  **cómo corregirlo:** Extender `PROP-04` o crear una propiedad específica de límite de cuerpo que, para `Content-Length` declarado y para exceso real con header ausente, falso o inválido, compruebe media type, conjunto completo de claves y valores fijos de ProblemDetails, y la correlación canónica e igual en header y cuerpo. Incluir `413` en la matriz de correlación de §4.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** `REQ-01.1`
  **qué dice el texto:** La cláusula tiene una condición compuesta (“Entrada válida” y Documento no registrado) y combina dos resultados independientes: persistir y emitir un `201` con el contrato completo de siete campos (`requirements.md:48`). La persistencia, el identificador y la representación HTTP requieren evidencias distintas, por lo que no cumple el criterio solicitado de una condición y un resultado observable por cláusula. El checklist la califica como atómica sin descomponerla (`checklist-transversal.md:38`).
  **cómo corregirlo:** Mantener el disparador y dividir el criterio en cláusulas EARS separadas: una para crear exactamente una Persona con los valores recibidos y otra para el `201` y su representación. Trazar las propiedades y pruebas de cada una a su cláusula nueva.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** `REQ-01.2`
  **qué dice el texto:** Bajo un único disparador, la cláusula exige a la vez el status/código de la respuesta y la invariancia de almacenamiento (“no persistir ningún cambio”) (`requirements.md:49`). Son resultados observables diferentes, uno HTTP y otro de estado, que la cláusula no puede aislar para una prueba de aceptación atómica.
  **cómo corregirlo:** Separar el rechazo `409 DOCUMENTO_DUPLICADO` de la garantía de que una Alta duplicada no altera la fila existente ni crea otra. Conservar la misma precedencia entre ambas cláusulas y enlazar la segunda a `PROP-02`.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** `REQ-01.3`
  **qué dice el texto:** La cláusula agrupa tres resultados: respuesta `422 ENTRADA_INVALIDA`, ausencia de persistencia y ausencia de reflexión de cualquier valor o clave recibidos (`requirements.md:50`). Además, “Entrada inválida” abarca cuerpo, esquema, `Content-Type`, query y mayoría de edad (`requirements.md:35-39`), con observables de seguridad y de estado distintos. La agrupación impide una trazabilidad uno-a-uno entre resultado y prueba.
  **cómo corregirlo:** Descomponer el criterio en una cláusula de mapeo de cada entrada inválida a `422`, otra de no mutación y otra de no reflexión. Declarar explícitamente que comparten el mismo disparador y conservar la tabla de precedencia; `PROP-03` y `PROP-04` pueden trazarse a los criterios resultantes.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** `REQ-01.4`
  **qué dice el texto:** El requisito universal combina la prohibición de Datos de la Persona en tres superficies independientes: registros de log, cuerpos de error y encabezados de error (`requirements.md:51`). Cada superficie tiene mecanismos y fallos distintos, y las propiedades actuales también las inspeccionan por caminos diferentes (`design.md:137, 143, 163`). Por ello no es un único resultado verificable de manera atómica.
  **cómo corregirlo:** Separar en cláusulas ubicuas: una para logs, una para cuerpos de error y una para encabezados de error, todas remitiendo a la misma definición de Datos de la Persona. Mantener pruebas con marcadores para cada clase de respuesta, incluido `413`.

## Conclusiones y recomendaciones

No se detectó una contradicción que merezca severidad CRITICAL: los recortes de autenticación, BOLA, idempotencia y concurrencia están expresamente fuera de alcance. No debería firmarse la especificación hasta cerrar las cuatro observaciones HIGH, en especial la ambigüedad de claves repetidas y el alcance de precedencia del límite de cuerpo; después conviene normalizar las cláusulas EARS para que la trazabilidad de aceptación no dependa de requisitos empaquetados.

**Totales: CRITICAL: 0, HIGH: 4, MEDIUM: 4, LOW: 0.**
