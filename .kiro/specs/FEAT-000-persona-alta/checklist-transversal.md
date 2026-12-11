# Checklist transversal — `FEAT-000`: Alta de persona
> Respuestas de esta Feature a `.kiro/spec-templates/checklist-transversal.md`. Cada pregunta queda cerrada con una cláusula (`REQ-*`), una definición (`requirements.md` §1.1 o `design.md`) o una exclusión explícita («Fuera de alcance», `requirements.md` §1). «R» es `requirements.md` y «D» es `design.md`.
## 1. Definiciones
- [x] **Longitud y blancos**: code points (`len()`); blanco es `str.isspace()`; se rechazan los caracteres de categoría Unicode `C*` (incluye ancho cero `Cf` y surrogates `Cs`); el texto se guarda tal cual, sin recortar. → R §1.1.
- [x] **Forma canónica de identificadores**: `id` es UUID v4 en minúsculas de 36 caracteres. El Documento no se normaliza: la forma recibida es la canónica (`CLR-03`). No hay rutas con identificador (sin consulta). → R §1.1, `REQ-01.1`.
- [x] **Instantes**: la respuesta no tiene instantes. Hoy sale del `Clock` inyectable, en UTC (`CLR-02`). → R §1.1.
- [x] **Estados**: la Persona no tiene estados ni transiciones (solo Alta). → R §1.
## 2. Autenticación y autorización
- [x] Fuera de alcance del ensayo: rutas públicas, sin JWT, sin roles, sin BOLA. → R §1 y `product.md` §6.
## 3. Precedencia de respuestas
- [x] **Tabla**: `413` de límite de cuerpo → `404`/`405` → `422` de forma (cuerpo, `Content-Type`, query) → `422` de Mayoría de edad → `409` → `201`; `500` ante falla inesperada sin persistir nada. El `413` se evalúa antes de procesar el cuerpo; no hay `401`. → R §3, `REQ-01.3`, `REQ-01.2`.
- [x] **`/health` y rutas inexistentes**: `/health` fuera de alcance; toda ruta inexistente, incluida `/personas/`, es `404` ProblemDetails. → R §1, D §3.2.
## 4. Validación de entradas
- [x] **Por campo**: tipos estrictos sin coerción, largos, alfabetos, enum cerrado, campos extra y cuerpo no objeto. → R §1.1, `REQ-01.3`.
- [x] **Query**: cualquier parámetro de query es Entrada inválida (`422`). → R §1.1, `REQ-01.3`.
- [x] **Tope del cuerpo**: 8.192 bytes crudos; `413` por `Content-Length` superior o por exceso real aun con header ausente, falso o no válido. → R §1.1.
- [x] **Claves JSON repetidas**: se rechazan con `422 ENTRADA_INVALIDA`, detectadas antes de Pydantic; cubiertas por `REQ-01.5`–`REQ-01.7` y `PROP-04`. → Registro de Change Request v1.2.0.
## 5. Errores y trazabilidad
- [x] **Formato único**: ProblemDetails con `type`, `title`, `status`, `detail`, `code` y `correlation_id`, incluidos `404`, `405` y `500`. → R §1.1, D §5.
- [x] **Reflexión**: ningún error refleja valores ni claves recibidos; `title` y `detail` son textos fijos. → `REQ-01.3`, `REQ-01.4`, `PROP-04`, `PROP-05`.
- [x] **Headers no consumidos**: se ignoran según HTTP; solo se valida `Content-Type` y el `X-Correlation-ID` entrante se ignora. → R §1.1, D §3.2.
- [x] **Correlación**: la genera el servidor en cada petición (UUID v4), va en `X-Correlation-ID` y en el cuerpo de error; un `X-Correlation-ID` recibido se ignora. → R §1.1.
## 6. Idempotencia
- [x] Fuera de alcance del ensayo: sin `X-Idempotency-Key`. Un Alta repetida con el mismo Documento responde `409`, no la respuesta original. → R §1, `REQ-01.2`.
## 7. Concurrencia y consistencia
- [x] **Control optimista**: no aplica; no hay actualizaciones. → `tech.md` §3.4.
- [x] **Dos Altas simultáneas del mismo Documento**: no tienen desenlace contractual; la restricción `UNIQUE` es sólo defensa en profundidad; la prueba con interleaving forzado queda fuera de alcance porque SQLite serializa las escrituras (`CLR-04`). → R §1, D §1.
- [x] **Falla de persistencia**: `500 ERROR_INTERNO`, un solo `commit` al final y nada persistido. → R §3, D §3.1.
## 8. Configuración y secretos
- [x] **Variables**: `AP_DATABASE_URL` opcional (`SecretStr`, por defecto `sqlite:///./alta_personas.db`); un valor que no empiece por `sqlite:` hace fallar el arranque. `AP_JWT_SECRET` no aplica. → D §3.2.
- [x] **Valores en errores**: el error de arranque no incluye el valor (`from None`); el engine usa `hide_parameters=True`. → D §3.2, D §5.
- [x] **Documentación**: `/docs` y `/redoc` apagados; `/openapi.json` expuesto (sin secretos ni datos). → D §3.2.
## 9. Seguridad transversal
- [x] **Logs**: sin Datos de la Persona; una línea por petición sin cuerpo ni query; el `500` registra solo la clase de la excepción. → `REQ-01.4`, `PROP-05`, D §5.
- [x] **Encabezados de versión**: la app no agrega encabezados de versión ni de servidor; el encabezado del servidor ASGI de despliegue queda fuera del código de esta Feature. → D §5.
- [x] **Listados**: no hay listados. → R §1.
## 10. Calidad del contrato
- [x] **Atomicidad**: 10 cláusulas, cada una con una condición y un resultado. La Mayoría de edad comparte el `422` con el resto de las Entradas inválidas (`CLR-01`).
- [x] **Cobertura**: cada cláusula tiene propiedad y tests concretos (D §4, «Verificación de las cláusulas»); cada estrategia cubre el dominio que declara.
- [x] **Oráculos independientes**: `PROP-02` usa un modelo de Documentos propio y `PROP-03` un umbral de 18 años calculado distinto de la fórmula de producción.
- [ ] **Antes de firmar**: `lint_spec` pasa; falta registrar el análisis de requisitos con el hash vigente y la auditoría spec-only, y cerrar los `CLR` marcados «Propuesta» con el cliente.
