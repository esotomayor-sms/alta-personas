---
inclusion: always
---
# Security & DevSecOps Policies (`security-policies.md`)

## 1. Principios de Seguridad por Diseño (Zero-Trust & Least Privilege)
Este documento define las reglas obligatorias que tanto el motor constructor (**Kiro**) como el motor auditor (**Antigravity Gatekeeper**) verifican en cada Feature Spec.

## 2. Controles Obligatorios en Código
1. **Autenticación y Autorización (Prevención BOLA / BFLA)**: **No aplica en el ensayo: ver `product.md`.**
   - Todo endpoint, salvo `GET /health`, exige `Authorization: Bearer <JWT>` válido (firma, `exp`, `aud`, `sub` y `roles`). Token ausente, mal formado, vencido o con firma inválida: `401` sin revelar el motivo.
   - Cada endpoint declara los roles permitidos; un rol no permitido recibe `403`.
   - El dueño de un recurso sale siempre del `sub` del token verificado, nunca del body, query o path. Toda consulta y mutación de repositorio filtra por dueño.
   - Un recurso ajeno responde igual que uno inexistente (`404`).
2. **Validación Estricta de Entradas**:
   - Todo payload externo que la Feature consume como dato de aplicación (HTTP body, query params, headers y webhooks) debe validarse con esquemas estrictos (Pydantic `extra="forbid"`, longitudes máximas de string, rangos numéricos y listas blancas de enums). Los headers no consumidos pueden ignorarse según HTTP si la spec lo declara explícitamente; nunca se reflejan ni se registran.
3. **Prevención de Inyecciones**:
   - **SQL**: Prohibido interpolar strings (`f"SELECT ... {var}"`) en consultas SQL. Usar exclusivamente parámetros enlazados del ORM/driver.
   - **Shell / OS**: Prohibido invocar `subprocess` con `shell=True` o con entradas de usuario.
   - **SSRF**: Si una Feature realiza peticiones salientes a URLs configurables, validar esquema (`https`), bloquear rangos IP privados/loopback/metadata (`169.254.169.254`, `127.0.0.0/8`, `10.0.0.0/8`).
4. **Gestión de Secretos y Datos Sensibles (PII)**:
   - **Cero Secretos en Código**: Prohibido incluir credenciales, API keys, tokens o claves privadas en código fuente, archivos de configuración versionados o tests.
   - **Redacción en Logs**: Prohibido registrar contraseñas, tokens JWT, encabezados `Authorization`, claves API o PII sensible en logs o mensajes de excepción devueltos al cliente.
5. **Seguridad de Sesiones y Cookies Web**: **No aplica en el ensayo: ver `product.md`.** No hay sesión.
   - Toda cookie de sesión o autenticación debe establecer `HttpOnly`, `Secure`, `SameSite=Lax` (o `Strict`) y tiempo de expiración explícito.
6. **Manejo Seguro de Errores**:
   - Las respuestas HTTP 4xx/5xx hacia el cliente deben seguir el formato estándar (`ProblemDetails` RFC 7807) sin exponer *stack traces*, nombres de tablas internas ni versiones de librerías.
   - El `500` también lleva `correlation_id` en el header y en el cuerpo.
   - Los `422` de validación no reflejan valores ni claves de la entrada (un marcador enviado en un campo inválido no aparece en la respuesta), y el `detail` de los errores de negocio no incluye identificadores, números de serie, nombres ni emails de personas.

## 3. Defectos recurrentes (hallados por los auditores en el ciclo de prueba)
1. **Validación con expresiones regulares**: usar `re.fullmatch` (o `\A…\Z`). `re.match` con `$` acepta un salto de línea final (`"clave\n"`).
2. **Autorización por objeto (BOLA)**: **No aplica en el ensayo: ver `product.md`.** Un recurso ajeno responde **exactamente igual** que uno inexistente (mismo status, `code` y cuerpo salvo `correlation_id`), aunque quien consulta tenga otros roles.
3. **Precedencia**: el límite de tamaño del cuerpo (`413`) se evalúa antes de autenticar (no leer cuerpos enormes de anónimos), y la autenticación (`401`) antes que `404`, `405` y `422`. La parte de `401`: **No aplica en el ensayo: ver `product.md`.**
4. **Telemetría nativa de los frameworks apagada** (p. ej. FastAPI): registra paths, query strings y mensajes de excepción.
5. **Errores de arranque sin valores**: la configuración usa `SecretStr` para secretos **y para URLs con credenciales** (`DATABASE_URL`), `hide_input_in_errors`, y los errores de parseo se relanzan sin encadenar el mensaje original (`from None`).
6. **Claims de JWT estrictos**: **No aplica en el ensayo: ver `product.md`.** `aud` como string exacto (no lista), `sub` no vacío ni solo espacios, algoritmo fijo (nunca `none`).
7. **Secretos de prueba** generados en el propio test (`secrets.token_urlsafe`), nunca versionados.
8. **Migraciones sin interpolación**: DDL solo con `op.*` o `sa.text()` con cadenas constantes; un test por AST lo verifica (f-strings, `%`, `+`, `.format` y variables como argumento de `execute`).
