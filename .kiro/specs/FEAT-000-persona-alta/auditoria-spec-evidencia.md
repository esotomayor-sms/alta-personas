- **severidad:** HIGH
  **cláusula o propiedad afectada:** `REQ-01.2`
  **qué dice el texto:** Exige responder `201` «con id UUID v4 canónico y los campos» de la Persona, pero no fija que el cuerpo sea JSON, su `Content-Type`, el conjunto exacto de claves, los tipos y representaciones de los valores, ni que `email` ausente se represente como `null`. `design.md` §3.2 y `PROP-01` agregan por su cuenta varias de esas condiciones, incluido que las claves sean exactamente siete.
  **cómo corregirlo:** Convertir la respuesta exitosa en un contrato completo en `REQ-01.2`: `application/json`, objeto con exactamente las siete claves indicadas, tipo y forma canónica de cada valor, igualdad con la entrada válida y regla explícita para `email` ausente. Trazar esas condiciones a la propiedad que las verifica.

- **severidad:** HIGH
  **cláusula o propiedad afectada:** `REQ-01.11`, `REQ-01.12` y diseño §3.1
  **qué dice el texto:** Las cláusulas cubren cualquier falla inesperada posterior al inicio del caso de uso y ordenan responder `500` sin persistir cambios. El diseño limita el `try` con rollback a `agregar` y `confirmar`. No define ni verifica qué ocurre si falla la construcción del DTO, la serialización de la respuesta o un paso posterior al `commit`: puede emitirse un `500` cuando la Persona ya quedó confirmada, incumpliendo `REQ-01.12`.
  **cómo corregirlo:** Delimitar de forma explícita qué fallas están cubiertas por la garantía de no persistencia, o diseñar el flujo para que todo paso capaz de fallar antes de la respuesta exitosa ocurra antes del `commit`. Agregar inyecciones de falla en cada límite definido, incluido un punto posterior al `commit`, y establecer el resultado contractual para ese caso.

- **severidad:** HIGH
  **cláusula o propiedad afectada:** `REQ-01.13`
  **qué dice el texto:** Ordena deshabilitar «la telemetría externa», pero no define qué cuenta como telemetría externa ni el universo verificable de mecanismos a bloquear. No se especifican integraciones, procesos, bibliotecas, destinos de red, variables de configuración ni evidencia operacional que demuestre la ausencia de cada uno.
  **cómo corregirlo:** Definir el alcance de telemetría externa y sus controles observables. Por ejemplo, identificar las integraciones permitidas o prohibidas, sus variables de configuración y los destinos de red, y exigir una verificación operacional que demuestre que están deshabilitados antes de procesar peticiones.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** `REQ-01.13`
  **qué dice el texto:** La misma cláusula combina tres resultados independientes: arrancar ASGI sin access log, no permitir telemetría externa y contar con configuración de despliegue más una prueba operacional. No es una cláusula atómica y un fallo no identifica cuál de las obligaciones se incumplió.
  **cómo corregirlo:** Separar al menos una cláusula para access log, otra para telemetría externa y otra, si se mantiene como requisito de aceptación, para la evidencia operacional. Dar a cada una un resultado observable y una verificación declarada.

- **severidad:** HIGH
  **cláusula o propiedad afectada:** `PROP-01`
  **qué dice el texto:** El enunciado afirma cubrir cualquier Entrada de Alta válida, pero su generador de email limita cada parte de la dirección a 126 code points. El requisito solo limita la longitud total a 254 y permite partes no vacías sin `@` ni espacios. Por ejemplo, un email válido con una parte local de 252 code points, `@` y una parte de un code point nunca se genera.
  **cómo corregirlo:** Generar constructivamente ambas partes con longitudes de 1 hasta el máximo que permita la longitud total de 254, sin imponer el límite inexistente de 126 por parte. Conservar ejemplos de frontera para partes de 1, 126, 127, 252 y para total 254.

- **severidad:** HIGH
  **cláusula o propiedad afectada:** `PROP-02`
  **qué dice el texto:** Declara secuencias de Altas válidas, pero reutiliza «la misma estrategia que `PROP-01`», incluida la restricción no especificada de 126 code points por cada parte del email. Por ello la propiedad de unicidad no cubre duplicados cuyo primer Alta usa un email válido con una parte de más de 126 code points.
  **cómo corregirlo:** Hacer que la estrategia de Altas válidas de `PROP-02` cubra el dominio real de email de §1.1, o reutilizar una estrategia corregida de `PROP-01`. Mantener en el pool de secuencias casos con emails de partes largas y cambios de email entre el primer Alta y su duplicado.

- **severidad:** HIGH
  **cláusula o propiedad afectada:** `PROP-04` y `REQ-01.7`
  **qué dice el texto:** `REQ-01.7` prohíbe reflejar valores **y claves** de la entrada. `PROP-04` solo exige que no aparezca el marcador `M`; cuando `M` está en el valor de una clave permitida, no detectaría una respuesta que filtrase la clave recibida, por ejemplo `nombre`, `apellido` o `email`, sin filtrar su valor. La estrategia tampoco convierte todas las claves permitidas en marcadores, porque sus nombres están fijados por el contrato.
  **cómo corregirlo:** Añadir aserciones separadas sobre el cuerpo y todos los encabezados de error que prohíban cada clave presente en la entrada, incluidas las seis claves permitidas y una clave extra generada. Conservar la comprobación de marcadores para valores y para nombres de claves extras o parámetros de query.

- **severidad:** HIGH
  **cláusula o propiedad afectada:** `PROP-05`
  **qué dice el texto:** Su universo de Altas válidas se define como generado «como en `PROP-01`», por lo que hereda el límite artificial de 126 code points para cada parte de email. La afirmación de que los Datos de la Persona no aparecen en logs ni errores no se ejercita para emails válidos con una parte de 127 a 252 code points.
  **cómo corregirlo:** Usar una estrategia de email válida que alcance toda la distribución permitida por §1.1, también al insertar marcadores. Incluir explícitamente casos de frontera de longitud de parte y de longitud total para las rutas `201`, `409`, `422`, `413` y `500` que correspondan.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** `PROP-02`
  **qué dice el texto:** La tabla de propiedades la vincula con `REQ-01.2`, aunque el comportamiento distintivo que verifica es el rechazo `409` y la ausencia de mutación para Documentos repetidos, propios de `REQ-01.3` y `REQ-01.4`. La matriz de trazabilidad al final de §5, en cambio, la vincula con `.3-.4`. Las dos fuentes de trazabilidad se contradicen y la fila no declara todas las cláusulas que pretende verificar.
  **cómo corregirlo:** Unificar la trazabilidad: vincular `PROP-02` con `REQ-01.3` y `REQ-01.4`, y dejar `REQ-01.2` solamente en una propiedad que compruebe íntegramente su contrato de respuesta, o ampliar esta propiedad para hacerlo y declararlo expresamente.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** `PROP-03`
  **qué dice el texto:** La tabla la enlaza con `REQ-01.1` y `REQ-01.3`, pero la rama de rechazo por minoría de edad devuelve `422 ENTRADA_INVALIDA` sin crear filas, que corresponde a `REQ-01.5` y `REQ-01.6`; no trata un Documento duplicado de `REQ-01.3`. La matriz final de §5 usa `.5-.6`, contradiciendo la tabla.
  **cómo corregirlo:** Declarar `REQ-01.5` y `REQ-01.6` como requisitos vinculados a la rama de rechazo de `PROP-03`. Si se conserva la cobertura de éxito, indicar de manera separada qué parte verifica `REQ-01.1`; eliminar `REQ-01.3` de esta propiedad salvo que se agregue una rama real de duplicado.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** `PROP-04`
  **qué dice el texto:** La tabla la vincula con `REQ-01.3` y `REQ-01.4`, que describen un Documento duplicado, mientras que su enunciado verifica entradas inválidas, `422`, `413`, ausencia de mutación y ausencia de reflexión. Esas obligaciones pertenecen a `REQ-01.5`, `REQ-01.6` y `REQ-01.7`, tal como indica de forma diferente la matriz al final de §5.
  **cómo corregirlo:** Reemplazar los requisitos vinculados de la fila por `REQ-01.5`, `REQ-01.6` y `REQ-01.7`. Dejar la cobertura de duplicados exclusivamente en la propiedad y pruebas concretas que tengan una precondición de Documento ya existente.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** `PROP-05`
  **qué dice el texto:** La tabla la relaciona con `REQ-01.4` y `REQ-01.2`, pero el enunciado trata la exclusión de Datos de la Persona de logs, cuerpos y encabezados de error. Esas garantías son `REQ-01.8`, `REQ-01.9` y `REQ-01.10`. La matriz de §5 las identifica correctamente, por lo que la trazabilidad interna no es consistente.
  **cómo corregirlo:** Cambiar los requisitos vinculados de la fila a `REQ-01.8`, `REQ-01.9` y `REQ-01.10`. Si la propiedad también pretende comprobar otra cláusula, añadir una aserción correspondiente y declararla sin sustituir las trazas de seguridad.

**Total: CRITICAL 0, HIGH 7, MEDIUM 5, LOW 0.**
