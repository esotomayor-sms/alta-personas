# Especificación de Requisitos (`requirements.md`) — `FEAT-000`: Alta de persona
> **Unidad de Gestión**: `1 Spec == 1 Feature` | **Versión**: `1.7.0` | **Talla**: `XS` (`1 SP`)
> **Estado Gate 1 (Analyze Requirements)**: `PENDIENTE`
> Antes de analizar y firmar, recorré [`checklist-transversal.md`](./checklist-transversal.md): cada pregunta se cierra con una cláusula, una definición o una exclusión explícita.
## 1. Contexto de Negocio y Valor para el Cliente (Preventa & Alcance)
- **Objetivo de Negocio**: la mesa de entradas de SMS anota personas en planillas sueltas y genera duplicados. Esta Feature expone el **Alta** de una **Persona** por API, con validación de datos y rechazo de Documentos repetidos. Ataca directamente el North Star de `product.md`: cero Personas duplicadas por Documento.
- **Actores Involucrados**: Cliente de la API (sin autenticación en el ensayo, ver «Decisiones del ensayo» de `product.md`).
- **Precondiciones / Dependencias de Otras Features**: ninguna. Es la primera Feature del producto (Product Wave 0).
- **Fuera de Alcance de esta Feature (Explicit Out-of-Scope)**:
  - Consulta, listado, paginación, modificación y baja de Personas. El producto solo tiene Alta (`product.md` §5).
  - Autenticación JWT, roles, autorización por objeto (BOLA), idempotencia por `X-Idempotency-Key` y trazabilidad por actor («Decisiones del ensayo»).
  - `GET /health`: lo usa el Sistema de Monitoreo, pero no forma parte de esta Feature.
  - Validación del Documento contra registros oficiales (RENAPER) y unicidad del email.
  - Encabezado `Location` en el `201`: no hay recurso consultable al que apunte.
  - Garantías ante Altas simultáneas del mismo Documento: el ensayo no promete un resultado bajo concurrencia ni lo prueba. La restricción `UNIQUE` queda como defensa en profundidad (`CLR-04`).
  - Medición del p95 del Alta (< 300 ms, `product.md` §1): es un KPI del producto y no se verifica en el Gate 2 de esta Feature.
### 1.1. Definiciones
- **Entrada de Alta**: cuerpo JSON de `POST /personas`. Es un **objeto** con exactamente estas claves (cualquier otra clave es inválida):

| Campo | Obligatorio | Tipo JSON | Regla (las expresiones se evalúan con `re.fullmatch`) |
| :--- | :---: | :---: | :--- |
| `nombre` | Sí | string | Texto de 1 a 100 **code points** (`len()` de Python); no compuesto solo por blancos (`str.isspace()`); sin caracteres de categoría general Unicode `C*` (`Cc`, `Cf`, `Cs`, `Co`, `Cn`). Se guarda tal cual se recibió, sin recortar. |
| `apellido` | Sí | string | Misma regla que `nombre`. |
| `tipo_documento` | Sí | string | Exactamente `DNI` o `PASAPORTE` (sensible a mayúsculas). |
| `numero_documento` | Sí | string | Si `tipo_documento = DNI`: `[1-9][0-9]{6,7}` (dígitos ASCII, sin cero inicial). Si `tipo_documento = PASAPORTE`: `[A-Z0-9]{6,9}` (ASCII en mayúsculas). Sin normalización: la forma recibida es la canónica. |
| `fecha_nacimiento` | Sí | string | `[0-9]{4}-[0-9]{2}-[0-9]{2}` que sea una fecha de calendario válida, mayor o igual a `1900-01-01`. |
| `email` | No | string o `null` | Ausente equivale a «sin email». Si está presente debe ser string (null es inválido), de hasta 254 code points y cumplir `re.fullmatch(r"\A[^@\s]+@[^@\s]+\Z", valor)`; exige una arroba, partes no vacías y sin espacios. Se guarda tal cual. No es único. |

- **Tipos estrictos**: no hay coerción. Un número, booleano, lista u objeto donde se espera string es inválido (p. ej. `numero_documento: 12345678`).
- **Hoy**: la fecha `Clock.now().astimezone(UTC).date()`. El reloj es inyectable; el dominio nunca llama a `date.today()` ni a `datetime.now()`.
- **Edad**: años cumplidos a Hoy, `hoy.year - nac.year - ((hoy.month, hoy.day) < (nac.month, nac.day))`. Quien nació un 29 de febrero cumple años el 1 de marzo en los años no bisiestos.
- **Mayoría de edad**: Edad ≥ 18. Una `fecha_nacimiento` posterior a Hoy nunca la cumple.
- **Límite del cuerpo**: `POST /personas` admite como máximo 8.192 bytes crudos. Si `Content-Length` declara más de 8.192 bytes, el Sistema responde `413` antes de leer o procesar el cuerpo. Si el encabezado está ausente, es falso o declara 8.192 o menos, el Sistema mide los bytes crudos realmente recibidos y responde `413` si superan 8.192; ninguna de esas formas permite superar el límite real. Los errores de protocolo que el servidor ASGI rechaza antes de crear una petición, incluido un `Content-Length` sintácticamente inválido, quedan fuera del contrato de esta API. Un `413` no persiste cambios ni refleja cuerpo, query ni encabezados.
- **Headers no consumidos**: los headers distintos de `Content-Type` y `X-Correlation-ID` no son payload de aplicación y se ignoran según HTTP. Solo se valida `Content-Type`; el `X-Correlation-ID` recibido se ignora y nunca se refleja.
- **Claves JSON repetidas**: un objeto JSON con cualquier clave repetida es Entrada inválida y responde `422 ENTRADA_INVALIDA`; el parser detecta duplicados antes de Pydantic.
- **Entrada inválida**: cualquiera de estas condiciones:
  1. el cuerpo no es JSON válido, tiene claves repetidas, no es un objeto JSON, falta algún campo obligatorio, sobra algún campo no declarado o algún campo presente incumple §1.1 (la ausencia de `email`, que es opcional, no es inválida);
  2. el `Content-Type` está ausente o no es `application/json` (se parsea como media type HTTP de máximo 256 bytes; `application/json` se compara sin distinción de mayúsculas; parámetros sintácticamente válidos se ignoran);
  3. la petición trae algún parámetro de query;
  4. la Persona no cumple la Mayoría de edad.
- **Datos de la Persona**: los valores recibidos o guardados de `nombre`, `apellido`, el Documento, `fecha_nacimiento` y `email`. El Documento es el par `tipo_documento` y `numero_documento`: `tipo_documento` solo (`DNI` o `PASAPORTE`) no identifica a nadie y no es un Dato de la Persona por sí mismo, así que un Documento se considera expuesto cuando aparece su `numero_documento`.
- **ProblemDetails**: cuerpo JSON (`application/problem+json`, RFC 7807) con `type`, `title`, `status`, `detail`, `code` y `correlation_id`. Todas las respuestas de error de la API usan este formato, incluidas `404`, `405` y `500`. El catálogo de códigos está en `design.md` §5.
- **Identificador de correlación**: UUID v4 que el servidor genera en cada petición. Se devuelve en el encabezado `X-Correlation-ID` de toda respuesta y en el `correlation_id` de todo ProblemDetails. Un `X-Correlation-ID` recibido se ignora.
---
## 2. Requisitos Funcionales y Criterios de Aceptación (Notación EARS)
### Requisito 1 (`REQ-01`): Alta de una Persona
**Historia de Usuario**: Como Cliente de la API, quiero dar de alta una Persona con sus datos validados, para que la mesa de entradas no registre Documentos repetidos ni datos inválidos.
#### Criterios de Aceptación (EARS)
- **`REQ-01.1` (Event-Driven)**: `WHEN el Cliente de la API envía POST /personas con una Entrada de Alta válida cuyo Documento no está registrado, THE Sistema SHALL persistir exactamente una Persona nueva con los valores recibidos.`
- **`REQ-01.2` (Event-Driven)**: `WHEN el Cliente de la API envía POST /personas con una Entrada de Alta válida cuyo Documento no está registrado, THE Sistema SHALL responder 201 con id UUID v4 canónico y los campos nombre, apellido, tipo_documento, numero_documento, fecha_nacimiento y email.`
- **`REQ-01.3` (Unwanted Behavior)**: `IF la Entrada de Alta es válida y ya existe una Persona con el mismo Documento, THEN THE Sistema SHALL responder 409 con code DOCUMENTO_DUPLICADO.`
- **`REQ-01.4` (Unwanted Behavior)**: `IF la Entrada de Alta es válida y ya existe una Persona con el mismo Documento, THEN THE Sistema SHALL no persistir ningún cambio.`
- **`REQ-01.5` (Unwanted Behavior)**: `IF la petición a POST /personas es una Entrada inválida, THEN THE Sistema SHALL responder 422 con code ENTRADA_INVALIDA.`
- **`REQ-01.6` (Unwanted Behavior)**: `IF la petición a POST /personas es una Entrada inválida, THEN THE Sistema SHALL no persistir ningún cambio.`
- **`REQ-01.7` (Unwanted Behavior)**: `IF la petición a POST /personas es una Entrada inválida, THEN THE Sistema SHALL no incluir valores ni claves de la entrada recibida en la respuesta.`
- **`REQ-01.8` (Ubiquitous)**: `THE Sistema SHALL excluir los Datos de la Persona de todo registro de log que emita.`
- **`REQ-01.9` (Ubiquitous)**: `THE Sistema SHALL excluir los Datos de la Persona de todo cuerpo de respuesta de error.`
- **`REQ-01.10` (Ubiquitous)**: `THE Sistema SHALL excluir los Datos de la Persona de todo encabezado de respuesta de error.`
- **`REQ-01.11` (Unwanted Behavior)**: `IF ocurre una falla inesperada después de iniciar el caso de uso, THEN THE Sistema SHALL responder 500 con code ERROR_INTERNO y ProblemDetails seguro con correlation_id.`
- **`REQ-01.12` (Unwanted Behavior)**: `IF ocurre una falla inesperada después de iniciar el caso de uso, THEN THE Sistema SHALL no persistir ningún cambio.`
---
## 3. Requisitos No Funcionales y de Seguridad Específicos de la Feature (`NFR`)
- Autorización y rendimiento no tienen cláusula propia en esta Feature: la autenticación está fuera del ensayo y el p95 queda fuera de alcance (§1).
- La exclusión de los Datos de la Persona (`REQ-01.4`) y la no reflexión de la entrada (`REQ-01.3`) cubren la política de PII y de manejo seguro de errores de `security-policies.md`.
- **Precedencia de respuestas** de `POST /personas` (gana la primera que aplica): límite de cuerpo excedido (`413`, global antes de enrutar) → ruta o método inexistente (`404` / `405`) → Entrada inválida por las condiciones 1 a 3 de §1.1 (`422`) → Mayoría de edad (`422`) → Documento duplicado (`409`) → `201`. Una falla inesperada posterior al inicio del caso de uso responde según `REQ-01.11` y `REQ-01.12`.
---
## 4. Registro de Clarificaciones (Analyze Requirements & Taller Cliente)
> Las decisiones las propuso el Spec Architect al redactar y el cliente las aceptó el 2026-12-11 (modo delegado del Gate 1).

| ID Pregunta | Ambigüedad / Gap Detectado por Kiro | Decisión Acordada con el Cliente | Cláusula EARS Actualizada |
| :---: | :--- | :--- | :---: |
| `CLR-01` | ¿Qué código lleva el rechazo por Mayoría de edad: uno propio o el de validación? | Aceptada por el cliente (modo delegado, 2026-12-11): el mismo `422 ENTRADA_INVALIDA` que el resto de las Entradas inválidas, para no superar las 4 cláusulas del ensayo. | `REQ-01.3` |
| `CLR-02` | ¿En qué zona horaria se calcula Hoy para la Mayoría de edad? | Aceptada por el cliente (modo delegado, 2026-12-11): UTC, la que entrega el `Clock` (`tech.md` §3.3). Entre las 21:00 y las 24:00 de Argentina, Hoy ya es el día siguiente. | `REQ-01.3` |
| `CLR-03` | ¿Qué formatos de `numero_documento` son válidos y cuál es su forma canónica? | Aceptada por el cliente (modo delegado, 2026-12-11): DNI `[1-9][0-9]{6,7}` y PASAPORTE `[A-Z0-9]{6,9}`, sin normalizar. Al no haber normalización, dos Documentos son iguales solo si son idénticos byte a byte. | `REQ-01.2`, `REQ-01.3` |
| `CLR-04` | ¿Qué pasa con dos Altas simultáneas del mismo Documento? | Aceptada por el cliente (modo delegado, 2026-12-11; revisada tras la auditoría spec-only, ronda 1): el ensayo no declara garantías ante Altas simultáneas. La restricción `UNIQUE (tipo_documento, numero_documento)` queda como defensa en profundidad, sin prueba de carrera (fuera de alcance, §1). | `REQ-01.2` |
| `CLR-05` | ¿El `422` lista los campos inválidos? | Aceptada por el cliente (modo delegado, 2026-12-11): no. El `detail` es un texto fijo; así no puede reflejar claves extra enviadas por el cliente. | `REQ-01.3` |
---
## 5. Checklist de Aprobación con el Cliente (Sign-Off Funcional / Demo UAT)
*(Esta misma tabla se utiliza en el Gate 1 para aprobar el alcance y en el Gate 3 durante la Demo UAT con el cliente)*
- [ ] `REQ-01` (`REQ-01.1`, `REQ-01.2`, `REQ-01.3`) — Validado en UAT
- [ ] `REQ-01.4` — Verificado por Antigravity Gatekeeper

### Operación segura de logs
- **`REQ-01.13` (Ubiquitous)**: `THE Sistema SHALL iniciar el servidor ASGI con access log deshabilitado y la telemetría externa deshabilitada o redactada de body, query y headers sensibles; la configuración de despliegue y una prueba operacional verifican esta condición.`
