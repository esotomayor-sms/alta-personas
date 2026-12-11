- **severidad:** `MEDIUM`
  **cláusula o propiedad afectada:** `REQ-01.1`
  **qué dice el texto:** Bajo el mismo `WHEN` reúne dos condiciones independientes (Entrada válida y Documento no registrado) y dos resultados observables: persistir una Persona y devolver un `201` con un contrato de respuesta completo.
  **cómo corregirlo:** Separar las condiciones y postcondiciones verificables en cláusulas atómicas, por ejemplo una para la creación/persistencia cuando el Documento no existe y otra para el contrato de la respuesta exitosa, conservando referencias cruzadas entre ambas.

- **severidad:** `MEDIUM`
  **cláusula o propiedad afectada:** `REQ-01.2`
  **qué dice el texto:** Para la condición de Documento duplicado exige a la vez un `409` con código determinado y la ausencia de cambios persistidos.
  **cómo corregirlo:** Dividir la respuesta HTTP y la inmutabilidad del estado en cláusulas verificables por separado para el mismo disparador de duplicado.

- **severidad:** `MEDIUM`
  **cláusula o propiedad afectada:** `REQ-01.3`
  **qué dice el texto:** La cláusula agrupa todas las causas de Entrada inválida, incluida la mayoría de edad, con tres resultados: `422`/código, no persistencia y no reflexión de valores ni claves.
  **cómo corregirlo:** Mantener una cláusula por causa o familia de validación con el mismo resultado HTTP, y separar de ella las garantías de no mutación y de no reflexión. Así cada comportamiento tiene un disparador y una postcondición comprobables de forma independiente.

- **severidad:** `MEDIUM`
  **cláusula o propiedad afectada:** `REQ-01.4`
  **qué dice el texto:** Una única cláusula exige excluir Datos de la Persona tanto de todos los logs como de todos los cuerpos y encabezados de error. Son superficies de salida distintas.
  **cómo corregirlo:** Separar la prohibición de registrar Datos de la Persona de la prohibición de incluirlos en respuestas de error, con verificaciones declaradas para cada superficie.

- **severidad:** `HIGH`
  **cláusula o propiedad afectada:** `PROP-03`
  **qué dice el texto:** El oráculo calcula `date(nac.year + 18, nac.month, nac.day)`, pero la propia propiedad fija el ejemplo `fecha_nacimiento = 9999-12-31`. Ese cálculo intenta construir el año `10017`, fuera del rango de `date`, y el único caso alternativo descrito es el 29 de febrero. La propiedad no puede evaluar el ejemplo que declara.
  **cómo corregirlo:** Definir explícitamente el oráculo cuando `nac.year + 18 > 9999`: la fecha no puede haber alcanzado la mayoría de edad para ningún `Hoy` representable y debe esperarse `422 ENTRADA_INVALIDA`. Implementar esa rama antes de construir la fecha umbral.

- **severidad:** `HIGH`
  **cláusula o propiedad afectada:** `PROP-03` / `REQ-01.3`
  **qué dice el texto:** El enunciado y la estrategia universal de `PROP-03` se limitan a fechas de nacimiento hasta `2100-12-31`, aunque §1.1 acepta cualquier fecha de calendario desde `1900-01-01` y, con el formato de cuatro dígitos, permite hasta `9999-12-31`. El ejemplo de `9999-12-31` confirma que el propio diseño reconoce ese dominio, pero lo deja fuera del universo formal y de la estrategia.
  **cómo corregirlo:** Extender el dominio formal y la estrategia a todas las fechas aceptadas por el requisito, incluyendo el tratamiento seguro de años cuyo umbral de 18 años excede `9999`; o imponer y documentar en §1.1 un máximo de fecha coherente si ese recorte es una decisión de producto.

- **severidad:** `HIGH`
  **cláusula o propiedad afectada:** `PROP-04`
  **qué dice el texto:** El enunciado promete el rechazo sin reflexión para *cualquier* Entrada inválida por las condiciones 1 a 3 de §1.1. Sin embargo, para `Content-Type` inválido la estrategia solo genera ausencia y `text/plain`; no cubre el resto del dominio declarado, como otros media types, valores malformados o variantes que no son `application/json` con parámetros admitidos. También enumera solo casos representativos de varias familias de cuerpo inválido.
  **cómo corregirlo:** Construir una estrategia a partir del predicado de invalidez completo, con particiones exhaustivas para todos los `Content-Type` no admitidos y para cada categoría de JSON/cuerpo definida. Si se pretende probar solo una muestra por categoría, restringir el enunciado para que no afirme universalidad sobre todas las Entradas inválidas.

- **severidad:** `HIGH`
  **cláusula o propiedad afectada:** `PROP-05`
  **qué dice el texto:** La propiedad afirma cubrir cualquier Alta válida, duplicada, menor de edad o inválida con Datos de la Persona marcados, pero la estrategia de Documento usa solo DNI de 8 dígitos y PASAPORTE de 9 caracteres. Omite DNI de 7 dígitos y PASAPORTE de 6, 7 y 8 caracteres, todos válidos según §1.1; por tanto, una filtración condicionada a esos largos no sería detectada.
  **cómo corregirlo:** Generar ambos tipos de Documento en todos sus largos válidos y comprobar cada valor concreto contra logs, cuerpos y encabezados. Si el marcador no puede formar parte de un DNI válido, conservar la comprobación de igualdad del valor completo y usar valores distingibles para cada longitud.

- **severidad:** `HIGH`
  **cláusula o propiedad afectada:** Precedencia de `POST /personas` / fallo de persistencia
  **qué dice el texto:** El requisito promete que una falla inesperada de persistencia responde `500 ERROR_INTERNO` sin dejar nada persistido. El diseño describe `rollback` para `IntegrityError` durante `flush`, pero no especifica la transacción ni el rollback cuando falla `confirmar()`/`commit()`. La afirmación «si `ejecutar` lanza, la sesión se cierra sin `commit`» no cubre una excepción lanzada por el propio `commit`, que ya fue invocado y puede tener resultado incierto.
  **cómo corregirlo:** Especificar el límite transaccional y el manejo de excepción de `commit`: rollback explícito y cierre de sesión en todo fallo previo a una confirmación exitosa. Para fallas de confirmación con resultado incierto, definir el contrato observable y no prometer «nada persistido» salvo que la infraestructura pueda garantizarlo; agregar una verificación que fuerce esa ruta.

Total: `CRITICAL` 0, `HIGH` 5, `MEDIUM` 4, `LOW` 0.
