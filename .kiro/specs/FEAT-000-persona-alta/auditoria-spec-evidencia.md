# Informe independiente de especificaciones — FEAT-000

## Matriz de precedencia revisada: `POST /personas`

| Regla | Código | Orden |
|---|---:|---:|
| Ruta o método inexistente | `404` / `405` | 1 |
| Entrada inválida por cuerpo, `Content-Type` o query | `422 ENTRADA_INVALIDA` | 2 |
| Persona menor de edad | `422 ENTRADA_INVALIDA` | 3 |
| Documento duplicado | `409 DOCUMENTO_DUPLICADO` | 4 |
| Alta válida | `201` | 5 |
| Falla inesperada de persistencia u otra excepción | `500 ERROR_INTERNO` | Terminal |

Autenticación, autorización por objeto e idempotencia están excluidas explícitamente para el ensayo. La precedencia publicada resuelve los solapamientos de entrada inválida con duplicado y de minoría de edad con duplicado; no se informa un hallazgo adicional de precedencia.

- **severidad:** `MEDIUM`  
  **cláusula o propiedad afectada:** Introducción de `requirements.md`  
  **qué dice el texto:** Exige recorrer `./checklist-transversal.md` antes del análisis y la firma, pero el archivo enlazado no existe en la ubicación indicada.  
  **cómo corregirlo:** Incorporar el checklist en esa ruta y mantenerlo versionado con la Feature, o eliminar el enlace y trasladar sus preguntas obligatorias a `requirements.md`.

- **severidad:** `MEDIUM`  
  **cláusula o propiedad afectada:** `REQ-01.1`  
  **qué dice el texto:** Ante una entrada válida y un Documento no registrado exige, en una misma cláusula, persistir una Persona y devolver un `201` con una representación completa y un identificador con varias condiciones. Son dos resultados observables independientes.  
  **cómo corregirlo:** Separar la persistencia de la Persona y el contrato de la respuesta `201` en cláusulas EARS distintas, cada una con una sola postcondición observable.

- **severidad:** `MEDIUM`  
  **cláusula o propiedad afectada:** `REQ-01.2`  
  **qué dice el texto:** Para el Documento duplicado combina en una sola cláusula el `409`, el `code = DOCUMENTO_DUPLICADO` y la ausencia de cambios persistidos.  
  **cómo corregirlo:** Mantener una cláusula para la respuesta de conflicto y otra para la inmutabilidad del almacenamiento ante el conflicto.

- **severidad:** `MEDIUM`  
  **cláusula o propiedad afectada:** `REQ-01.3`  
  **qué dice el texto:** Para una Entrada inválida exige a la vez `422`, un código concreto, ausencia de persistencia y ausencia de valores o claves recibidos en la respuesta.  
  **cómo corregirlo:** Dividir el resultado HTTP, la garantía de no mutación y la garantía de no reflexión en cláusulas independientes y trazables.

- **severidad:** `MEDIUM`  
  **cláusula o propiedad afectada:** `REQ-01.4`  
  **qué dice el texto:** La cláusula reúne la exclusión de Datos de la Persona de registros de log, cuerpos de error y encabezados de error. Cada canal puede fallar y verificarse de forma independiente.  
  **cómo corregirlo:** Declarar una cláusula para logs, otra para cuerpos de error y otra para encabezados de error, preservando la definición común de Datos de la Persona.

- **severidad:** `HIGH`  
  **cláusula o propiedad afectada:** `PROP-01`  
  **qué dice el texto:** El enunciado es universal para cualquier Entrada de Alta válida y cualquier Hoy en que cumpla la Mayoría de edad, pero la estrategia limita Hoy a instantes entre `1950-01-01` y `2100-12-31`. Ni `requirements.md` ni el contrato de `Clock` imponen esos límites.  
  **cómo corregirlo:** Acotar el enunciado formal al intervalo que se generará, o generar todo el rango que admite el contrato de `Clock` y las fechas de nacimiento permitidas por el requisito.

- **severidad:** `HIGH`  
  **cláusula o propiedad afectada:** `PROP-02`  
  **qué dice el texto:** La propiedad se declara sobre secuencias de Altas válidas, pero la estrategia de Documentos de PASAPORTE solo menciona los largos extremos de 6 y 9 caracteres. El requisito admite también 7 y 8 caracteres.  
  **cómo corregirlo:** Generar PASAPORTE con cada largo permitido de 6 a 9 y mantener el pool con pares iguales y distintos para probar la unicidad sobre todo el dominio declarado.

- **severidad:** `HIGH`  
  **cláusula o propiedad afectada:** `PROP-03`  
  **qué dice el texto:** El enunciado cuantifica cualquier fecha de nacimiento válida por forma. Esa forma admite cualquier fecha de calendario de cuatro dígitos desde `1900-01-01`, pero la estrategia termina en `2100-12-31`; también limita Hoy a 1950–2100 sin límite equivalente en los requisitos.  
  **cómo corregirlo:** Generar fechas hasta el máximo que permite el formato y valores de Clock dentro de su contrato, o restringir expresamente el requisito y el enunciado a un intervalo común.

- **severidad:** `HIGH`  
  **cláusula o propiedad afectada:** `PROP-05`  
  **qué dice el texto:** La aserción para respuestas `409` y `422` comprueba `nombre`, `apellido`, `numero_documento`, `fecha_nacimiento` y `email`, pero omite `tipo_documento`. La definición de Datos de la Persona y `REQ-01.4` incluyen explícitamente `tipo_documento`.  
  **cómo corregirlo:** Incluir `tipo_documento` en las aserciones de cuerpo y encabezados, y verificar ambos valores permitidos sin confundirlos con texto fijo legítimo del protocolo.

- **severidad:** `HIGH`  
  **cláusula o propiedad afectada:** `PROP-05`  
  **qué dice el texto:** El enunciado cubre cualquier Alta inválida con Datos de la Persona marcados, pero la estrategia solo dice que se ejecuta «una variante inválida» sin definir las mutaciones ni demostrar cobertura de todas las causas de Entrada inválida. Un camino de error específico puede filtrar datos y quedar fuera de la propiedad.  
  **cómo corregirlo:** Definir una estrategia compuesta que cubra cada causa de invalidez de §1.1, incluyendo JSON inválido, cuerpo no objeto, campos ausentes o extra, tipos, límites, formatos, `Content-Type` y query, preservando un marcador de Datos de la Persona en cada caso.

- **severidad:** `HIGH`  
  **cláusula o propiedad afectada:** Definición «Identificador de correlación»  
  **qué dice el texto:** Se exige un UUID v4 nuevo por petición, el mismo valor en `X-Correlation-ID` y en todo `ProblemDetails`, y que se ignore el encabezado entrante. La verificación declarada solo compara encabezado y cuerpo para un `500`; no cubre `201`, `404`, `405`, `409`, `422`, unicidad por petición ni el rechazo del valor proporcionado por el cliente.  
  **cómo corregirlo:** Declarar propiedades o pruebas de integración que cubran todas las clases de respuesta, validen UUID v4 canónico, igualdad encabezado-cuerpo en cada error, valores nuevos por petición e ignorar un `X-Correlation-ID` entrante.

- **severidad:** `HIGH`  
  **cláusula o propiedad afectada:** `CLR-04`, exclusión de prueba de carrera y `testing-tdd.md` §4.3  
  **qué dice el texto:** La aclaración garantiza que dos Altas simultáneas del mismo Documento dejan una sola Persona y devuelven `409` a la segunda, pero deja explícitamente fuera de alcance el interleaving forzado. La política de testing exige una prueba determinista cuando se declara una garantía concurrente; las pruebas propuestas de `PROP-02` son secuenciales.  
  **cómo corregirlo:** O bien eliminar la garantía concurrente del alcance del ensayo, o bien declarar una verificación determinista compatible con el motor de datos elegido que demuestre los dos desenlaces y la unicidad bajo contención.

- **severidad:** `HIGH`  
  **cláusula o propiedad afectada:** Definición de Entrada inválida, condición 2 (`Content-Type`)  
  **qué dice el texto:** El requisito admite expresamente parámetros de media type, como `application/json; charset=utf-8`. Las propiedades y verificaciones declaradas solo mencionan como casos `Content-Type` ausente o `text/plain`; ninguna prueba declarada verifica que el caso válido con parámetros sea aceptado.  
  **cómo corregirlo:** Añadir una prueba o propiedad de Alta válida con `application/json; charset=utf-8` y, de ser pertinente, otras variantes sintácticamente válidas de parámetros, conservando los rechazos de media types no permitidos.

- **severidad:** `HIGH`  
  **cláusula o propiedad afectada:** `REQ-01.4` y verificación declarada para `500`  
  **qué dice el texto:** `REQ-01.4` prohíbe Datos de la Persona en todo cuerpo y encabezado de respuesta de error. La verificación del `500` solo afirma que no registra el mensaje de excepción y que no deja filas; no declara aserciones de ausencia de cada Dato de la Persona en el cuerpo y encabezados del `500`. `PROP-05` tampoco cubre el camino `500`.  
  **cómo corregirlo:** Forzar un `500` durante un Alta que contenga marcadores para todos los Datos de la Persona y comprobar que ninguno aparece en el cuerpo, encabezados ni registros de log, además de conservar la comprobación de atomicidad y correlación.

**Total: CRITICAL 0, HIGH 9, MEDIUM 5, LOW 0.**
