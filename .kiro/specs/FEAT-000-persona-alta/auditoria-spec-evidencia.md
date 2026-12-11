# Informe independiente de auditoría de especificaciones — FEAT-000

## Alcance y evidencia revisada

Revisión documental y de especificación, sin código ni pruebas. La ausencia de código y pruebas no se evaluó como hallazgo.

Se leyeron íntegramente `requirements.md` (81 líneas), `design.md` (168 líneas) y todas las políticas bajo `.kiro/steering/`:

- `product.md`
- `progress-protocol.md`
- `security-policies.md`
- `structure.md`
- `tech.md`
- `testing-tdd.md`

Se recorrieron en orden las doce cláusulas `REQ-01.1` a `REQ-01.12`, las cinco propiedades `PROP-01` a `PROP-05` y todas las preguntas transversales solicitadas.

## Hallazgos

1. **severidad:** HIGH  
   **cláusula o propiedad afectada:** `REQ-01.8`; diseño §5, control «PII y logs»; `PROP-05`  
   **qué dice el texto:** `REQ-01.8` exige excluir los Datos de la Persona de *todo* registro de log emitido por el Sistema. El diseño promete que los loggers de `alta_personas` no registran cuerpo ni query, pero declara que el access log del servidor ASGI «queda fuera del código de esta Feature». `PROP-05` menciona que una configuración operacional lo desactiva o redacta, sin convertir esa configuración en un contrato, artefacto de despliegue ni verificación. Una petición inválida puede llevar Datos de la Persona en la query o en headers; un access log ASGI que registre la URL o encabezados incumpliría `REQ-01.8`.
   **cómo corregirlo:** Incorporar al alcance una cláusula operacional verificable que prohíba o redacte body, query y headers sensibles en el servidor ASGI, identificar el mecanismo y su configuración de despliegue, y verificarlo. Alternativamente, acotar explícitamente `REQ-01.8` a los logs que controla la aplicación, si esa reducción fue aceptada por el cliente.

2. **severidad:** MEDIUM  
   **cláusula o propiedad afectada:** trazabilidad de `REQ-01.1` a `REQ-01.12` en `requirements.md` §3 y §4; `design.md` §4, filas `PROP-02` a `PROP-05` y lista «Verificación de las cláusulas fuera de las propiedades»  
   **qué dice el texto:** La especificación contiene referencias incompatibles con las cláusulas atómicas vigentes. Por ejemplo, `requirements.md` §3 atribuye la exclusión de Datos de la Persona a `REQ-01.4` y la no reflexión a `REQ-01.3`, aunque esas cláusulas tratan el Documento duplicado; las clarificaciones `CLR-01`, `CLR-02` y `CLR-05` apuntan también a `REQ-01.3` para decisiones de mayoría de edad o entrada inválida. En `design.md`, `PROP-04` se vincula a `REQ-01.3` y `REQ-01.4` aunque verifica entrada inválida, y `PROP-05` se vincula a las cláusulas de alta/duplicado en vez de las cláusulas de logs y errores. La lista de verificaciones concretas etiqueta como `REQ-01.2`, `REQ-01.3` y `REQ-01.4` escenarios que corresponden a otras cláusulas. El resumen final de trazabilidad da parte de las asociaciones correctas, por lo que el documento ofrece más de una fuente contradictoria para el mismo trazado.
   **cómo corregirlo:** Normalizar todas las referencias después de la partición atómica de requisitos. En particular: duplicado y no mutación por duplicado deben apuntar a `REQ-01.3` y `REQ-01.4`; rechazo, no mutación y no reflexión de entrada inválida a `REQ-01.5` a `REQ-01.7`; logs, cuerpo y encabezados de error a `REQ-01.8` a `REQ-01.10`; y fallas inesperadas a `REQ-01.11` y `REQ-01.12`. Dejar una única matriz de trazabilidad coherente entre clarificaciones, propiedades y verificaciones concretas.

## Revisión cláusula por cláusula

| Cláusula | Atomicidad | Verificabilidad y observabilidad | Patrón EARS | Contradicción conductual |
|---|---|---|---|---|
| `REQ-01.1` | Sí: alta persistida. | Sí: una Persona y valores recibidos. | `WHEN … SHALL` correcto. | No observada. |
| `REQ-01.2` | Sí: respuesta exitosa. | Sí: `201`, UUID v4 canónico y campos enumerados. | `WHEN … SHALL` correcto. | No observada. |
| `REQ-01.3` | Sí: respuesta ante Documento duplicado. | Sí: `409` y código fijo. | `IF … THEN … SHALL` correcto. | No observada. |
| `REQ-01.4` | Sí: ausencia de mutación ante duplicado. | Sí: estado persistido contrastable. | `IF … THEN … SHALL` correcto. | No observada. |
| `REQ-01.5` | Sí: rechazo de entrada inválida. | Sí: `422` y código fijo. | `IF … THEN … SHALL` correcto. | No observada. |
| `REQ-01.6` | Sí: ausencia de mutación ante entrada inválida. | Sí: estado persistido contrastable. | `IF … THEN … SHALL` correcto. | No observada. |
| `REQ-01.7` | Sí: no reflexión de entrada. | Sí: cuerpo de respuesta inspeccionable; definición de entrada precisa. | `IF … THEN … SHALL` correcto. | No observada. |
| `REQ-01.8` | Sí: exclusión de PII de logs. | Sí, salvo el vacío operacional señalado en el hallazgo 1. | `THE Sistema SHALL` correcto. | No observada entre cláusulas. |
| `REQ-01.9` | Sí: exclusión de PII de cuerpos de error. | Sí: Datos de la Persona definidos en §1.1. | `THE Sistema SHALL` correcto. | No observada. |
| `REQ-01.10` | Sí: exclusión de PII de encabezados de error. | Sí: encabezados contrastables. | `THE Sistema SHALL` correcto. | No observada. |
| `REQ-01.11` | Sí: respuesta para falla inesperada. | Sí: `500`, código, ProblemDetails y correlación están definidos. | `IF … THEN … SHALL` correcto. | No observada. |
| `REQ-01.12` | Sí: ausencia de mutación ante falla inesperada. | Sí: persistencia contrastable y rollback diseñado. | `IF … THEN … SHALL` correcto. | No observada. |

No se detectaron cláusulas EARS vagas que carezcan de código, formato o condición observable, ni pares de cláusulas con el mismo disparador y resultados observables contradictorios. El hallazgo 2 afecta la trazabilidad documental, no la semántica de esas cláusulas.

## Revisión de propiedades

| Propiedad | Trazabilidad y cobertura | Invariante frente a ejemplo | Cobertura de estrategia |
|---|---|---|---|
| `PROP-01` | Cita requisito y cubre alta, respuesta, UUID y fila; el resumen la asocia con `REQ-01.1` y `REQ-01.2`. | Invariante universal. | Cubre tipos de Documento, todos sus largos, email ausente/null/válido, Unicode permitido y rango declarado de Hoy. |
| `PROP-02` | Cubre modelo de unicidad, respuesta de repetición y conservación de la primera fila. La cita de requisito de la fila es incompleta frente a lo que prueba; forma parte del hallazgo 2. | Invariante sobre secuencias. | Cubre secuencias de 1 a 20, pools repetidos de 1 a 4, ambos tipos y largos de Documento. |
| `PROP-03` | Cubre frontera de mayoría, rechazo y no creación; sus referencias directas deben normalizarse según el hallazgo 2. | Invariante con oráculo independiente, no ejemplo. | Cubre fechas de nacimiento válidas completas, futuras, límite no representable y bordes de 29 de febrero. |
| `PROP-04` | Cubre rechazo, no mutación, no reflexión, claves repetidas y límite de cuerpo; las referencias directas están desfasadas, según hallazgo 2. | Invariante universal por familias de entrada inválida. | Declara tipos, extras, formatos, blancos, Unicode `C*`, tamaños, JSON, query, Content-Type y ambos caminos de `413`. |
| `PROP-05` | Cubre no exposición en logs y respuestas de error; sus referencias directas están desfasadas, según hallazgo 2. No cierra los logs ASGI externos, según hallazgo 1. | Invariante universal, no caso único. | Cubre Alta válida, duplicada, menor, inválida y `413`, con marcadores y captura de `LogRecord` de los loggers de aplicación. |

Las verificaciones concretas declaradas en diseño complementan las propiedades para `404`, `405`, `500`, configuración, correlación y las cláusulas no cubiertas exclusivamente por PBT. No se identificó una propiedad que sea un ejemplo aislado presentado como universal ni una estrategia más estrecha que el dominio que su propio enunciado declara.

## Revisión transversal

### Precedencia: `POST /personas`

| Regla | Código / resultado | Orden |
|---|---|---:|
| Límite de cuerpo crudo excedido, declarado o real | `413 CUERPO_DEMASIADO_GRANDE` | 1, global antes de enrutar. |
| Autenticación | Excluida explícitamente del ensayo. | No aplica. |
| Autorización por rol u objeto | Excluida explícitamente del ensayo. | No aplica. |
| Ruta inexistente o método no admitido | `404 RECURSO_NO_ENCONTRADO` / `405 METODO_NO_PERMITIDO` | 2. |
| Forma, tipo, claves, JSON, Content-Type o query inválidos | `422 ENTRADA_INVALIDA` | 3. |
| Mayoría de edad no cumplida | `422 ENTRADA_INVALIDA` | 4. |
| Documento ya registrado | `409 DOCUMENTO_DUPLICADO` | 5. |
| Alta válida | `201 Created` | 6. |
| Falla inesperada iniciada durante el caso de uso | `500 ERROR_INTERNO` y rollback | Manejo excepcional definido por `REQ-01.11` y `REQ-01.12`. |

La precedencia cierra las combinaciones relevantes: `413` gana a las posteriores; ruta/método gana a la validación; validación de forma gana a mayoría y conflicto; mayoría gana a conflicto. No se halló una combinación simultánea de fallas dentro del alcance sin ganador definido.

### Resto de controles transversales

| Tema | Resultado de la revisión |
|---|---|
| Acceso por objeto y propiedad desde token | Excluido explícitamente por `product.md` §6 y `requirements.md` §1. No hay identidad, token ni recursos de usuario consultables. |
| Idempotencia | Excluida explícitamente por `product.md` §6, `requirements.md` §1 y `tech.md` §3.1. No es hallazgo para este ensayo. |
| Validación estricta | Cerrada: cuerpo objeto con claves exactas, `strict=True`, sin coerción, largos, enum, expresiones con `re.fullmatch`, fechas de calendario, query rechazada, único header de aplicación validado y headers restantes ignorados/no registrados. |
| Error uniforme, reflexión y `500` | Cerrado: ProblemDetails con seis miembros definidos, handlers para `404`, `405` y `500`, textos fijos y correlación en cuerpo/encabezado; los Datos de la Persona se excluyen de cuerpos y encabezados de error. |
| Concurrencia | Garantías de Altas simultáneas excluidas de forma expresa. La restricción `UNIQUE` queda declarada como defensa en profundidad. No se exige control de versiones porque no existen actualizaciones. |
| Persistencia parcial | Cerrado: una sola confirmación al final y rollback exactamente una vez ante fallo en `agregar` o `confirmar`; el diseño especifica que no persisten cambios. |
| Secretos y configuración | Cerrado: `AP_DATABASE_URL` es `SecretStr`, errores de arranque fijos y sin encadenamiento, parámetros SQL ocultos; JWT no aplica. |
| Logs y datos sensibles | Parcialmente cerrado para los loggers de aplicación; queda el hallazgo 1 para logs del ASGI/despliegue. |
| Tamaño de cuerpo | Cerrado: máximo real de 8.192 bytes, comprobación previa de `Content-Length` y medición limitada a 8.193 bytes si falta o no es fiable. |
| Definiciones | Cerradas: longitudes por code points, blanco mediante `str.isspace()`, caracteres `C*` prohibidos, formas canónicas de Documento e ID, sin normalización, fecha de referencia UTC de `Clock`, y regla explícita para 29 de febrero. |
| Cookies, SSRF, shell, migraciones y telemetría saliente | No aplican al alcance declarado: no hay sesión/autenticación, llamadas salientes, subprocess, migraciones ni telemetría añadida. |

**Totales: CRITICAL 0 / HIGH 1 / MEDIUM 1 / LOW 0.**
