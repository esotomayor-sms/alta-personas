---
feature_id: "FEAT-000"
spec_version: "1.9.0"
updated_at: "2026-12-13T03:39:25Z"
updated_by: "wf-coder"
---
<!--
  ARCHIVO DE PROGRESO DE UNA FEATURE (estado operativo compartido entre sesiones)
  Destino: .kiro/progress/FEAT-000.md. NO va dentro de .kiro/specs/.

  Reglas de uso:
  1. NO es fuente de verdad. Mandan el código, los tests, requirements.md y design.md.
     Leelo para ubicarte y después verificá contra ellos antes de actuar.
  2. Prosa del constructor: el Gatekeeper (Antigravity) y los revisores internos NO deben leerlo.
  3. La sección "Estado actual" la genera un script entre los marcadores sfgf:generated. No editar a mano.
  4. Un solo escritor por wave: el paso orquestador, al cerrar cada wave. Las tareas paralelas no escriben.
  5. Tamaño máximo orientativo: 150 líneas. La bitácora conserva solo las últimas 10 entradas.
  6. Prohibido incluir secretos, tokens, credenciales o datos personales.
  7. Al llegar a RELEASED: pasar las decisiones vigentes a design.md (§ Decisiones de implementación)
     y mover este archivo a .kiro/progress/_archive/.
-->
# Progreso — `FEAT-000`: Alta de persona

> Spec: [`.kiro/specs/FEAT-000-persona-alta/`](../specs/FEAT-000-persona-alta/) · Plan: `tasks.md` · Gestión: `feature-meta.yaml`

## 1. Estado actual
<!-- sfgf:generated:start -->
- **Estado**: `RELEASED`
- **Tareas**: 0/9 tareas
- **Último commit**: `011af3b`
- **Tests**: sin ejecución reciente
- **Gate 2**: intento 6 — `APPROVED`
- **Actualizado**: 2026-12-17T20:17:26+00:00
<!-- sfgf:generated:end -->









## 2. Próximo paso
Gate 3 aceptado (recibo `UAT-FEAT-000-001`, 13/13 cláusulas, firma del cliente en modo delegado por autorización del responsable del ciclo) y Feature en `RELEASED` en la rama. Falta el merge del PR #10 a `main` (es el release; la rama queda `BEHIND` y se mergea como admin, desvío registrado) y que release-please arme la versión. Al cerrar: pasar las decisiones vigentes a `design.md` y archivar este progreso.
## 3. Decisiones tomadas
> Decisiones de implementación no explícitas en `design.md`. Se pasan a `design.md` al cerrar la Feature.

| ID | Decisión | Motivo | Requisito / Propiedad | Fecha |
| :---: | :--- | :--- | :---: | :---: |
| D1 | `PersonaDTO` usa Pydantic v2 con `strict=True` para garantizar tipos estrictos. | Consistencia con `EntradaAltaPersona` y validación estricta de la API. | REQ-01.2 | 2026-12-12 |
| D2 | El middleware de correlación también verifica `Content-Length` antes de procesar el cuerpo. | Optimización: rechaza `413` sin leer el cuerpo si el header declara más de 8KB. | REQ-01.5 | 2026-12-12 |
| D3 | El router parsea JSON manualmente con `object_pairs_hook` para detectar claves duplicadas antes de Pydantic. | REQ-01.5 exige rechazar claves repetidas antes de la validación de esquema. | REQ-01.5 | 2026-12-12 |
| D4 | `EntradaAltaPersona.tipo_documento` usa `Literal["DNI", "PASAPORTE"]` en lugar de `TipoDocumento` para compatibilidad con JSON. | Pydantic strict mode no coerciona strings a enums. | REQ-01.5 | 2026-12-12 |
| D5 | El repositorio traduce `IntegrityError` a `DocumentoDuplicadoError` solo para la restricción `uq_personas_documento` con mensaje exacto. | Otros IntegrityError (ej. colisión de PK) deben ser 500. | REQ-01.3 | 2026-12-12 |
| D6 | Email usa `model_validator(mode="before")` para rechazar null explícito; ausente es válido. | requirements.md §1.1 exige distinguir null de ausencia. | REQ-01.5 | 2026-12-12 |
| D7 | `fecha_nacimiento` valida con `date.fromisoformat()` y piso 1900-01-01. | requirements.md §1.1 exige formato ISO y límite inferior. | REQ-01.5 | 2026-12-12 |
| D8 | `Content-Type` validado con máximo 256 bytes, media type case-insensitive y parámetros RFC 7230. | CR-03 exige validar sintaxis completa de parámetros. | REQ-01.5 | 2026-12-12 |
| D9 | Middleware usa etiqueta `<unmatched>` para rutas no resueltas, nunca el path crudo. | CR-05: Evita filtrar datos sensibles en URLs. | REQ-01.8 | 2026-12-12 |
| D10 | Router delega composición en `wiring.obtener_alta_persona()`. | Cumple regla presentation → infrastructure prohibida. | Arquitectura | 2026-12-12 |
| D11 | PBT tests no fijan `max_examples`; usan perfil Hypothesis. | El perfil `gate` debe controlar los 500 ejemplos. | PROP-01-05 | 2026-12-12 |
| D12 | El router verifica tamaño real del cuerpo después de leerlo, no solo Content-Length. | CR-02: El límite no debe depender del header. | REQ-01.5 | 2026-12-12 |
| D13 | `app.py` importa `tables` antes del lifespan para registrar tablas en metadata. | CR-01: Evita error 500 por tabla inexistente en arranque limpio. | REQ-01.2 | 2026-12-12 |
| D14 | El router decodifica UTF-8 estricto antes de parsear JSON, rechazando UTF-16/UTF-32. | CR-04: JSON debe estar codificado en UTF-8. | REQ-01.5 | 2026-12-12 |
| D15 | Middleware usa try/except para garantizar log en errores 500. | CR-05: Emitir log de petición incluso en errores no manejados. | REQ-01.11 | 2026-12-12 |

## 4. Enfoques descartados
> Para que la siguiente sesión no los vuelva a intentar.

| Enfoque | Razón |
| :--- | :--- |
| Usar `TipoDocumento` directamente en `EntradaAltaPersona` | Pydantic strict mode no coerciona strings a enums. |
| Validar email solo con longitud | requirements.md §1.1 exige regex completo. |
| Usar `re.match` con `$` | Acepta salto de línea final; usar `re.fullmatch`. |
| Usar substring para detectar IntegrityError | Debe ser coincidencia exacta del mensaje. |
| Usar `dateutil.parser` para fecha_nacimiento | design.md exige `date.fromisoformat`. |
| Usar el path crudo como fallback en `_obtener_path_template` | CR-05: Filtra PII en logs. Usar `<unmatched>`. |
| Mockear servicio con dependency_overrides para test 500 | TestClient de Starlette relanza excepciones después del handler. |

## 5. Bloqueos y preguntas abiertas
| ID | Pregunta o bloqueo | Para quién | Estado |
| :---: | :--- | :--- | :---: |

> Una pregunta que cambia el comportamiento acordado no se resuelve acá: se eleva al Spec Architect y, si corresponde, entra como Change Request.

## 6. Notas de entorno

## 7. Bitácora (últimas 10 entradas)
| Fecha y hora (UTC) | Wave | Autor | Entrada |
| :---: | :---: | :--- | :--- |
| 2026-12-17T20:20:00Z | Gate 3 | Kiro | Guion UAT externo 7/7 sobre `011af3b`; recibo `UAT-FEAT-000-001` (SHA-256 `3cf213b1…`) con el cliente en modo DELEGADO, completado por el agente por autorización explícita. Registrado con `registrar_aceptacion` y `set_status --to RELEASED` en la rama. |
| 2026-12-16T20:45:00Z | Gate 2 | Kiro | Intento 6 APPROVED sin hallazgos (EARS 13/13, PROP 5/5). Registrado con `registrar_gate2 --run 49896233331` y verificado con `verificar_gate2`. |
| 2026-12-16T20:15:00Z | Remediación Gate 2 | Kiro | Intento 5 remediado en una vuelta: el middleware contiene el 500 sin relanzarlo a Uvicorn, Content-Type según RFC 9110 (quoted-string, sin ReDoS), JSON con surrogates sueltos o recursión excesiva es 422, Allow: POST en 405/413, `desde_entorno` con `from None`, tests de precedencia y de arranque, marcas de trazabilidad. 182 tests, 96,09 % con perfil gate; bandit, semgrep, gitleaks y controles SF-GF en verde. |
| 2026-12-16T18:30:00Z | Remediación Gate 2 | Kiro | Registrado el intento 4 con `--max-attempts 5`, cherry-pick del mapa de impacto (grupo D) y corregidos en una vuelta los 13 HIGH: estrategias PBT de PROP-01, 02, 04 y 05 al dominio de design.md §4 y aserciones exactas en los tests de 500, lifespan, 404 y reversión (verificadas con mutantes). Sin cambios en `src/` ni en el contrato. 147 tests, 95,37 % con perfil gate; handoff, freeze, metas, mapa, lint_spec y lint_tests en verde. |
| 2026-12-13T03:39:12Z | Handoff Gate 2 | Kiro | Aprobada la revisión semántica. Pasaron ambas matrices FEAT-001/FEAT-002, controles de gobernanza y seguridad, Gitleaks con checksum, `check_freeze` y `validar_handoff_gate2`. La rama queda preparada para el push autorizado que inicia solo el intento 2 de CI; sin resultado Gate 2/Gate 3 local. |
| 2026-12-13T00:05:00Z | FEAT-002 | Kiro | Reconstruida la evidencia PBT PROP-01 a PROP-05 sobre `crear_app` real, registrados los hallazgos formales críticos/altos y añadida la supresión Gitleaks por fingerprint exacto del falso positivo archivado. Verificaciones locales completas aprobadas; variable no secreta configurada y título del PR corregido. Sin push ni Gate 2/Gate 3 local. |
| 2026-12-12T16:15:00Z | Corrección | Kiro | Corregidos findings adicionales de revisión interna (CR-04 a CR-16): UTF-16/UTF-32 rejection, log en 500, LogRecord inspection, JSON no objeto, claves duplicadas, 404/405 sin reflejar datos, postcondiciones unitarias. 93 tests, 92% cobertura. |
| 2026-12-12T15:05:00Z | Corrección | Kiro | Corregidos 15 findings de revisión interna (CR-01 a CR-15): tables registration, body size bypass, Content-Type params, path template fallback, logs 413, date.fromisoformat, coverage omit. 80 tests, 92% cobertura. Commit 276767f. |
| 2026-12-12T04:10:00Z | Corrección | Kiro | Corregidos 13 findings de revisión interna (CR-01 a CR-13): email regex/null, fecha piso 1900, Content-Type 256 bytes, IntegrityError exacto, PBT sin max_examples, router usa wiring, logs con plantilla de ruta. 72 tests, 92% cobertura. |
| 2026-12-12T03:20:00Z | 4 | Kiro | PBTs implementados: PROP-01 a PROP-05 con Hypothesis. 56 tests pasan, 86.80% cobertura. Commit b0ca0ae. |
