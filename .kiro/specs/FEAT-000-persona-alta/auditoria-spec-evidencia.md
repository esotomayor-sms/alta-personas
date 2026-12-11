# Informe de auditoría independiente de especificaciones — FEAT-000

- **severidad:** `MEDIUM`  
  **cláusula o propiedad afectada:** `REQ-01.1`  
  **qué dice el texto:** Bajo un único disparador exige persistir una Persona nueva, responder `201`, devolver una estructura con siete claves, generar un UUID v4 canónico y conservar todos los valores recibidos. Son varias postcondiciones observables en la misma cláusula.  
  **cómo corregirlo:** Separar la creación/persistencia, el estado `201`, el contrato del cuerpo y la generación/formato del identificador en cláusulas EARS con identificadores propios y una postcondición observable por cláusula.

- **severidad:** `MEDIUM`  
  **cláusula o propiedad afectada:** `REQ-01.2`  
  **qué dice el texto:** La cláusula combina dos precondiciones verificables (entrada válida y Documento existente) y tres resultados independientes: `409`, `code = DOCUMENTO_DUPLICADO` y ausencia de cambios persistidos.  
  **cómo corregirlo:** Mantener una cláusula para la selección del rechazo por duplicado y dividir el código ProblemDetails y la ausencia de mutación en cláusulas o verificaciones explícitas separadas.

- **severidad:** `MEDIUM`  
  **cláusula o propiedad afectada:** `REQ-01.3`  
  **qué dice el texto:** Para una Entrada inválida exige a la vez `422`, `code = ENTRADA_INVALIDA`, ninguna persistencia y que no aparezca ningún valor ni clave recibidos en la respuesta. Cada efecto requiere evidencia distinta.  
  **cómo corregirlo:** Descomponer el rechazo, el contrato de ProblemDetails, la inmutabilidad y la no reflexión en cláusulas EARS atómicas. Referenciar la definición de Entrada inválida desde cada una para conservar la misma condición.

- **severidad:** `MEDIUM`  
  **cláusula o propiedad afectada:** `REQ-01.4`  
  **qué dice el texto:** En una sola cláusula prohíbe los Datos de la Persona tanto en todos los logs como en cuerpos y encabezados de todas las respuestas de error. Logs, cuerpos y encabezados son canales de observación distintos.  
  **cómo corregirlo:** Crear una cláusula para registros de log y otra para respuestas de error; si se conserva la segunda, separar cuerpo y encabezados o declarar una verificación compuesta que los cubra expresamente.

- **severidad:** `MEDIUM`  
  **cláusula o propiedad afectada:** `requirements.md` §3, «Precedencia de respuestas de `POST /personas`»  
  **qué dice el texto:** La regla concentra en una sola oración la selección entre `404`, `405`, dos etapas de `422`, `409`, `201` y el caso `500`. No está expresada como cláusulas EARS atómicas ni identifica los casos de precedencia como requisitos verificables individuales.  
  **cómo corregirlo:** Convertir la tabla de precedencia en cláusulas identificadas, una por combinación relevante de fallas simultáneas y una por resultado ganador, más una cláusula independiente para el rollback y `500` ante una falla inesperada.

- **severidad:** `HIGH`  
  **cláusula o propiedad afectada:** `PROP-02`  
  **qué dice el texto:** El enunciado es universal para «cualquier secuencia de Altas válidas», pero la estrategia sólo genera listas de 1 a 20 elementos y documentos desde un pool de 1 a 4 pares. Es un dominio estrictamente menor que el declarado; no ejercita secuencias más largas ni cardinalidades de documentos distintas.  
  **cómo corregirlo:** Acotar el enunciado al máximo de 20 Altas y 4 Documentos, o ampliar la estrategia para que el espacio declarado no tenga esos límites. Si se mantiene un límite operativo para el test, declararlo como alcance de la propiedad, no como una invariante universal.

- **severidad:** `HIGH`  
  **cláusula o propiedad afectada:** `PROP-04`  
  **qué dice el texto:** El enunciado cubre «cualquier» Entrada inválida por las condiciones 1 a 3 de §1.1, pero la estrategia enumera representantes de familias. Por ejemplo, para exceso de longitud genera 101 code points en vez de todas las longitudes inválidas, y para email genera 255 en vez de todo el dominio de longitudes superiores a 254. El mismo problema aparece en formatos inválidos, tipos y media types: se prueban muestras, no el espacio universal declarado.  
  **cómo corregirlo:** O bien redefinir la propiedad como cobertura de familias de mutación concretas, o bien construir estrategias complementarias que generen todos los rangos inválidos, alfabetos/formas no admitidos, tipos JSON incorrectos y media types no admitidos que afirma cubrir el enunciado.

- **severidad:** `HIGH`  
  **cláusula o propiedad afectada:** `PROP-05`  
  **qué dice el texto:** Declara cobertura para «cualquier» Alta válida, duplicada, de menor edad o inválida con marcadores, pero las Altas inválidas se restringen a las mutaciones representativas de `PROP-04`. Por transitividad, no cubre todas las entradas inválidas que el enunciado universal promete, incluidos los rangos y formatos inválidos que esa estrategia no genera.  
  **cómo corregirlo:** Limitar el enunciado a las familias de entradas generadas por `PROP-04`, o ampliar la generación de `PROP-05` para abarcar el mismo dominio completo de entradas inválidas que declara. Mantener marcadores en cada canal de Datos de la Persona que pueda existir para cada familia.

**Total:** `CRITICAL` 0, `HIGH` 3, `MEDIUM` 5, `LOW` 0.
