- **severidad:** HIGH
  **cláusula o propiedad afectada:** `PROP-04`
  **qué dice el texto:** El enunciado afirma que «para cualquier Entrada inválida ... dentro de cuerpos de hasta 8.192 bytes» la respuesta es `422`, pero su propia estrategia incluye `Content-Length` superior a 8.192. `requirements.md` §1.1 y la precedencia de §3 exigen `413` cuando ese encabezado declara un tamaño mayor, aunque el cuerpo real mida 8.192 bytes o menos.
  **cómo corregirlo:** Separar explícitamente los dominios: la rama `422` debe exigir que no se active el límite declarado ni real; la rama `413` debe cubrir por separado `Content-Length > 8192` y cuerpos reales de más de 8.192 bytes. Mantener la aserción de no mutación y de no reflexión en ambas ramas.

- **severidad:** HIGH
  **cláusula o propiedad afectada:** Estrategia compartida de `PROP-01` y `PROP-02`
  **qué dice el texto:** Ambas propiedades se enuncian sobre cualquier Entrada de Alta válida, pero para `email` la estrategia solo dice «generado desde la expresión mínima de §1.1». No define un generador que cubra el dominio declarado: strings Unicode de 1 a 254 code points que cumplan `\A[^@\s]+@[^@\s]+\Z`, además de la ausencia del campo. Esa descripción permite probar solo un subconjunto simple de emails válidos.
  **cómo corregirlo:** Declarar una estrategia constructiva y acotada por code points para ambas partes del email, con alfabeto de todos los caracteres permitidos por la expresión, longitudes hasta 254 y ejemplos de frontera. Reutilizar esa estrategia en ambas propiedades y conservar la alternativa de email ausente.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** Claves JSON repetidas de `requirements.md` §1.1 y diseño §3.2/§5
  **qué dice el texto:** El requisito exige que el parser detecte claves duplicadas antes de Pydantic. El diseño enumera «claves repetidas» como causa de `422`, pero solo diseña `EntradaAltaPersona` con Pydantic y no asigna a ningún componente ni define el mecanismo de parseo que preserve y rechace duplicados. Un parser JSON convencional puede quedarse con la última ocurrencia antes de que Pydantic vea el objeto.
  **cómo corregirlo:** Añadir al diseño un parser o `object_pairs_hook` concreto, su ubicación en presentación, el orden exacto `límite → parseo sin duplicados → Pydantic`, y el mapeo de su excepción a `422 ENTRADA_INVALIDA`. Vincularlo también a la prueba de `PROP-04`.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** Trazabilidad de `PROP-01` a `PROP-05` en `design.md` §4 y §5
  **qué dice el texto:** La columna «Requisito EARS Vinculado» contradice la matriz final y la sección «Trazabilidad de cláusulas atómicas». Por ejemplo, `PROP-02` se vincula a `REQ-01.2` aunque especifica el `409` y la ausencia de cambios de `REQ-01.3`/`REQ-01.4`; `PROP-04` se vincula a `.3`/`.4` aunque verifica `.5`–`.7`; y `PROP-05` se vincula a `.4`, `.2`, `.3` aunque verifica `.8`–`.10`. Las etiquetas de «Verificación de las cláusulas fuera de las propiedades» también atribuyen casos de entrada inválida y de `500` a requisitos distintos de los que los definen.
  **cómo corregirlo:** Establecer una única matriz de trazabilidad y usarla de forma consistente en toda la sección: `PROP-01` → `.1-.2`, `PROP-02` → `.3-.4`, `PROP-03` → `.5-.6`, `PROP-04` → `.5-.7`, `PROP-05` → `.8-.10`; mantener `.11-.13` con sus verificaciones concretas u operacionales. Corregir las etiquetas de los bloques de verificación para que coincidan con esa matriz.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** `REQ-01.13`
  **qué dice el texto:** La cláusula reúne tres resultados independientes: arrancar sin access log ASGI, deshabilitar toda telemetría externa y verificar ambos mediante configuración y prueba operacional. No es atómica: una implementación puede cumplir cualquiera de esas partes y fallar las otras, sin que el requisito identifique cuál postcondición incumplió.
  **cómo corregirlo:** Dividirla en cláusulas EARS separadas para access log, telemetría externa y evidencia operacional. Dejar en el diseño el detalle de la prueba que cubre cada cláusula.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** Evidencia de despliegue de `REQ-01.13` en `design.md` §2 y §5
  **qué dice el texto:** El requisito exige «la configuración de despliegue y una prueba operacional». El diseño dice que el despliegue versionado usa Uvicorn con `--no-access-log`, pero no identifica un archivo, un manifiesto ni otro artefacto versionado que contenga esa configuración; además aclara que el servidor ASGI «no está en `pyproject.toml`» y que el access log queda fuera del código de la Feature. Por lo tanto la prueba operacional no tiene una fuente concreta que inspeccionar.
  **cómo corregirlo:** Nombrar e incorporar al mapa de impacto el artefacto versionado de despliegue, o declarar expresamente su ruta y propietario si vive fuera de este repositorio. Definir que la prueba operacional inspecciona ese artefacto y verifica tanto `access_log=False` o equivalente como la ausencia de telemetría externa.

- **severidad:** LOW
  **cláusula o propiedad afectada:** Definición «Límite del cuerpo» de `requirements.md` §1.1 y diseño §3.2
  **qué dice el texto:** Ambos textos usan `Content-Length` «falso» sin definirlo. No establecen si comprende un valor que no coincide con los bytes recibidos, valores negativos, encabezados múltiples o valores que el servidor normaliza antes de ASGI. Esto impide saber qué entradas pertenecen al contrato `413` y cuáles son errores de protocolo excluidos.
  **cómo corregirlo:** Definir «falso» como una declaración presente cuyo valor decimal no coincide con el tamaño realmente recibido, y enumerar el tratamiento de valores negativos y múltiples encabezados. Si se delegan al servidor ASGI, incluirlos explícitamente en la exclusión de errores de protocolo; si llegan a la aplicación, fijar su código y precedencia.

Total: CRITICAL 0, HIGH 2, MEDIUM 4, LOW 1.
