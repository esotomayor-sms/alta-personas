# Informe de auditoría independiente de especificaciones — FEAT-000

## Resumen

Se recorrieron completos `requirements.md`, `design.md`, `checklist-transversal.md` y todas las políticas de `.kiro/steering/`. La ausencia de código y de tests no se evaluó como defecto. Se detectaron dos defectos `HIGH` y uno `LOW`. No se detectaron contradicciones que cambien una respuesta observable entre las cláusulas funcionales, por lo que no hay hallazgos `CRITICAL`.

## Evidencia del recorrido

### Cláusulas de requisitos

| Bloque recorrido, en orden | Atomicidad, verificabilidad y EARS | Resultado |
| --- | --- | --- |
| R §1: objetivo, actores, dependencias y exclusiones | Son contexto, alcance o exclusiones, no criterios EARS. Las exclusiones de autenticación, autorización por objeto, idempotencia, `413`, garantías de carrera y p95 son explícitas. | Sin hallazgo funcional. |
| R §1.1, `Entrada de Alta` y tabla de seis campos | Son definiciones declarativas, no cláusulas EARS. Especifican objeto cerrado, obligatoriedad, tipos, límites, alfabetos, `re.fullmatch`, fechas y representación canónica. | Verificables. La cobertura de cadenas inválidas de `PROP-04` tiene el defecto informado en H-01. |
| R §1.1, tipos estrictos, Hoy, Edad, mayoría de edad y Entrada inválida | Definen coerción, reloj UTC inyectable, fórmula de edad, rama de 29 de febrero, parámetros de query y los tres grupos de invalidez. | Verificables; el orden frente a duplicado se cierra en R §3. |
| R §1.1, Datos de la Persona, ProblemDetails e identificador de correlación | Definen qué no se expone, el formato y los campos de error, y UUID v4 generado por servidor. | Verificables. |
| `REQ-01.1` | Patrón `WHEN … THE Sistema SHALL`; resultado observable (`201`, persistencia y cuerpo con forma/valores definidos). | Sin contradicción. |
| `REQ-01.2` | Patrón `IF/THEN`; resultado observable (`409 DOCUMENTO_DUPLICADO` y ausencia de cambio). | Sin contradicción. |
| `REQ-01.3` | Patrón `IF/THEN`; resultado observable (`422 ENTRADA_INVALIDA`, sin cambio ni reflexión). | Sin contradicción. |
| `REQ-01.4` | Patrón ubicuo `THE Sistema SHALL`; la prohibición sobre logs, cuerpos y encabezados es observable con captura de logs y respuestas. | Sin contradicción. |
| R §3, NFR y precedencia | Declara orden y códigos para cada categoría aplicable, además de `500 ERROR_INTERNO` sin persistencia. | Sin contradicción de códigos u orden dentro del alcance. |
| R §4, `CLR-01` a `CLR-05` | Cierran código de edad, UTC, canonicidad de documento, carreras e información del `422`. | Sin contradicción observable con los requisitos; `CLR-04` excluye una garantía de resultado de carrera. |
| R §5, lista de UAT | Es una lista de aprobación, no una cláusula EARS. | Sin hallazgo. |

### Cláusulas de diseño

| Bloque recorrido, en orden | Resultado |
| --- | --- |
| D §1, arquitectura y secuencia | La separación de validación, mayoría de edad, restricción única, commit y handlers corresponde con los requisitos. La frase sobre concurrencia no promete un código de respuesta de carrera y, por tanto, no contradice la exclusión de R §1/`CLR-04`. |
| D §2, mapa de componentes | Traza cada componente a los requisitos aplicables. No es una cláusula EARS de comportamiento externo. |
| D §3.1, contratos de dominio, repositorio, transacción y recursos | Define tipos, UUID, tabla, `UNIQUE`, traducción de errores, rollback, una sola confirmación y ciclo de vida de sesiones. La falla de persistencia queda cerrada con `500` y rollback. |
| D §3.2, API, validación, respuesta, códigos y configuración | Especifica endpoint, barra final, `Content-Type`, esquema estricto, respuesta, códigos, documentación y configuración saneada. No define el tratamiento de encabezados externos distintos de `Content-Type`; véase H-02. |
| D §5, errores y seguridad | Fija catálogo de códigos, textos, `ProblemDetails`, descarte de datos de validación, logging y secretos. |

### Propiedades y estrategia

| Propiedad | Trazabilidad, invariante y cobertura | Resultado |
| --- | --- | --- |
| `PROP-01` | Cita `REQ-01.1`; es una invariante universal de alta válida, respuesta y fila persistida. Genera ambos tipos de documento y todos sus largos, los estados de email y el rango temporal declarado. | Sin hallazgo. |
| `PROP-02` | Cita `REQ-01.2`; es una invariante de modelo para secuencias, no un ejemplo aislado. Cubre documentos repetidos y mismo número con tipos distintos. | Sin hallazgo. |
| `PROP-03` | Cita `REQ-01.1` y `REQ-01.3`; usa un oráculo independiente y cubre fechas 1900–9999, fronteras, futuros y 29 de febrero. | Sin hallazgo. |
| `PROP-04` | Cita `REQ-01.3` y `REQ-01.4`; es universal y comprueba respuesta, no reflexión y ausencia de mutación. Su estrategia acota varias familias de strings inválidos a 1.000 code points aunque el enunciado no las acota. | H-01. |
| `PROP-05` | Cita `REQ-01.4`, `REQ-01.2` y `REQ-01.3`; es una invariante sobre logs y errores con marcadores. La cobertura de `500`, `404` y `405` se declara además en la verificación fuera de las propiedades. | Sin hallazgo. |
| D §4, verificaciones fuera de propiedades | Declara pruebas concretas para los casos que no constituyen propiedades, incluida precedencia, errores `500`, correlación, configuración y rutas/métodos. | Sin hallazgo de trazabilidad. |

### Preguntas transversales

| Tema | Evidencia y cierre |
| --- | --- |
| Precedencia por operación | La tabla siguiente reproduce el orden normativo de `POST /personas`. No hay autenticación ni autorización en este ensayo. |

| Operación/regla | Código | Orden |
| --- | ---: | ---: |
| Ruta inexistente | `404 RECURSO_NO_ENCONTRADO` | 1, antes de evaluar entrada |
| Método no admitido sobre ruta existente | `405 METODO_NO_PERMITIDO` | 1, antes de evaluar entrada |
| Autenticación | No aplica, explícitamente fuera de alcance en R §1 y `product.md` §6 | No aplica |
| Autorización / acceso por objeto | No aplica, explícitamente fuera de alcance en R §1 y `product.md` §6 | No aplica |
| Forma de cuerpo, `Content-Type` o query | `422 ENTRADA_INVALIDA` | 2 |
| Estado: mayoría de edad | `422 ENTRADA_INVALIDA` | 3 |
| Conflicto: Documento existente | `409 DOCUMENTO_DUPLICADO` | 4 |
| Alta válida | `201` | 5 |
| Falla inesperada de persistencia u otra excepción | `500 ERROR_INTERNO` sin nada persistido | Error excepcional; D §3.1 define rollback |

El solapamiento entrada inválida/duplicado y menor de edad/duplicado tiene ganador `422` y está declarado también en D §4. No hay `413`, por exclusión expresa. La combinación de dos altas simultáneas del mismo Documento no fija un desenlace contractual por exclusión expresa en R §1 y `CLR-04`; la restricción `UNIQUE` se declara solo como defensa en profundidad.

| Tema | Cierre |
| --- | --- |
| Acceso por objeto | Fuera de alcance explícito. No hay lectura de recursos, no existe propietario ni se acepta uno desde cliente. |
| Idempotencia | Fuera de alcance explícito en R §1 y `product.md` §6. `X-Idempotency-Key` no es parte del contrato. |
| Validación de entradas | R §1.1/D §3.2 cubren objeto cerrado, tipos estrictos, máximos, formatos, campos extra y query desconocida. Falta el cierre de headers exigido por la política; H-02. |
| Errores | R §1.1 y D §5 definen un `ProblemDetails` único, incluidos `404`, `405` y `500`, con textos fijos y sin reflexión. |
| Concurrencia y fallas | El control de versiones no aplica porque no hay actualización. R §1/`CLR-04` excluyen resultados de altas concurrentes. R §3 y D §3.1 cierran la falla intermedia con rollback y `500`. |
| Seguridad y configuración | R §1 excluye tamaño máximo de cuerpo. D §3.2/D §5 usan `SecretStr`, mensajes fijos, `from None`, `hide_parameters=True` y restricciones sobre logs. H-02 cubre la omisión de validación de headers frente a la política obligatoria. |
| Definiciones | R §1.1 define code points, blancos, caracteres `C*`, UUID, canonicidad de documento y Hoy UTC desde `Clock`. |

## Hallazgos

1. **severidad:** `HIGH`  
   **cláusula o propiedad afectada:** `PROP-04` (estrategia de generación)  
   **qué dice el texto:** El enunciado afirma cubrir «*cualquier* Entrada inválida» de las condiciones 1 a 3 de R §1.1 y que «cada familia de mutación cubre su rango completo». Sin embargo, la estrategia limita a `101..1000` code points los textos largos de `nombre` y `apellido`, a `255..1000` los emails largos, y a hasta 1.000 code points varios documentos inválidos. R §1.1 no establece máximos para entradas inválidas: cualquier string de longitud mayor que el máximo válido, incluso de 1.001 o más code points, sigue siendo una Entrada inválida. La estrategia es más estrecha que el dominio universal que declara la propiedad.  
   **cómo corregirlo:** Ajustar el enunciado para que declare explícitamente el subdominio hasta 1.000 code points, o, preferiblemente, definir estrategias sin tope superior artificial para las familias de longitud inválida y mantener casos de frontera. Si existe un límite de transporte que justifique el tope, incorporarlo como requisito, código y precedencia explícitos, en vez de ocultarlo en la estrategia.

2. **severidad:** `HIGH`  
   **cláusula o propiedad afectada:** `security-policies.md` §2.2 frente a R §1.1 «Entrada inválida» y D §3.2 «Headers requeridos»  
   **qué dice el texto:** La política obligatoria exige validar con esquemas estrictos «todo payload externo (HTTP body, query params, headers, webhooks)». R §1.1 solo clasifica como inválido el `Content-Type` ausente/no JSON y D §3.2 solo declara ese header requerido. No hay una cláusula que defina cuáles otros headers son aceptados, ignorados o rechazados, ni sus formatos y límites. Por ello, la validación de headers no es verificable frente a la política y deja sin cerrar el comportamiento de encabezados externos no definidos.  
   **cómo corregirlo:** Tomar una decisión de contrato y registrarla en requisitos y diseño. Si la política pretende validar todos los headers de aplicación, definir la lista permitida, formato, máximos, código y precedencia para desconocidos o malformados. Si los headers no consumidos no son payload de aplicación, corregir explícitamente el alcance de §2.2 y declarar que solo `Content-Type` se valida en esta Feature, mientras los demás se ignoran según el protocolo, con excepción del `X-Correlation-ID` ya definido.

3. **severidad:** `LOW`  
   **cláusula o propiedad afectada:** `checklist-transversal.md` §4, referencia a D §3.2; R §1.1 «Entrada de Alta»  
   **qué dice el texto:** El checklist afirma que las claves JSON repetidas «se toma[n] [con] el último valor» y cita «D §3.2 (comportamiento del parser)». D §3.2 no contiene esa regla ni identifica un parser o una configuración que la haga contractual; R §1.1 tampoco define si miembros JSON repetidos se rechazan o se resuelven por último valor. La regla existe solo como afirmación del checklist con una cita que no la respalda.  
   **cómo corregirlo:** Mover la decisión a R §1.1 y D §3.2, indicando de forma verificable si las claves repetidas se rechazan o si se conserva el último valor, y añadir la verificación correspondiente. Si se adopta «último valor», nombrar el parser/configuración que la garantiza; si se adopta rechazo, indicar `422 ENTRADA_INVALIDA` y su precedencia.

## Conclusiones y recomendaciones

Las cláusulas EARS funcionales tienen disparadores, códigos y resultados observables, y la precedencia dentro del alcance está definida. Las exclusiones de autenticación, autorización por objeto, idempotencia, límite de cuerpo y resultado de carreras son explícitas, por lo que no se informan como ausencias. Antes de la firma, deben cerrarse H-01 y H-02 y corregirse la trazabilidad de claves JSON repetidas de L-01. No se implementó ningún cambio.

**Totales: CRITICAL 0, HIGH 2, MEDIUM 0, LOW 1.**
