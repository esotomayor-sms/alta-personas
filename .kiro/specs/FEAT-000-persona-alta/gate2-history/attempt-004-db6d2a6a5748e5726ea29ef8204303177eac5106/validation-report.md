# Reporte del Gate 2 — `FEAT-000`

- **Veredicto**: **❌ REJECTED**
- **Clasificación**: `FORMAL_EVALUATION`
- **Modo**: `full` · **Versión de spec**: `1.9.0`
- **Commit evaluado**: `db6d2a6a5748e5726ea29ef8204303177eac5106`
- **Gatekeeper**: `0.4.6` sobre `google-antigravity-sdk`
- **Fecha**: `2026-12-16T15:47:52+00:00`

## 1. Pre-flight determinista
| Check | Estado | Exit | Duración (s) |
| :--- | :---: | :---: | ---: |
| Linter (ruff) | `PASS` | 0 | 0.0 |
| Formato (ruff format) | `PASS` | 0 | 0.0 |
| Tipos (mypy) | `PASS` | 0 | 3.1 |
| Fronteras de arquitectura | `PASS` | None | 0.0 |
| Tests unitarios, de integración y PBT con cobertura | `PASS` | 0 | 44.1 |
| SAST (bandit) | `PASS` | 0 | 0.6 |
| Dependencias vulnerables (pip-audit) | `PASS` | 0 | 2.5 |

## 2. Resumen
| Métrica | Valor |
| :--- | :---: |
| Cláusulas EARS verificadas | 12 / 13 |
| Propiedades PBT verificadas | 1 / 5 |
| Hallazgos CRITICAL / HIGH | 2 / 15 |
| Hallazgos MEDIUM / LOW | 3 / 4 |
| Auditores con error | 0 |

## 3. Trazabilidad de requisitos
| Requisito | Estado | Implementación | Tests | Brecha |
| :---: | :---: | :--- | :--- | :--- |
| `REQ-01.1` | `VERIFIED` | `src/alta_personas/modules/personas/presentation/router.py:126-217`, `src/alta_personas/modules/personas/presentation/schemas.py:19-94`, `src/alta_personas/modules/personas/application/alta_persona.py:28-77`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:23-60`, `src/alta_personas/modules/personas/infrastructure/tabla_personas.py:9-20` | `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_crea_persona`, `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_sin_email`, `tests/integration/test_cr_findings.py::TestCR13UnitPostconditions::test_alta_confirma_y_verifica_fila`, `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_alta_valida_ida_y_vuelta` | — |
| `REQ-01.2` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:48-77`, `src/alta_personas/modules/personas/application/dto.py:45-56`, `src/alta_personas/modules/personas/presentation/router.py:210-217` | `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_persona_responde_201`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_sin_email`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_pasaporte_valido`, `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_alta_valida_ida_y_vuelta` | — |
| `REQ-01.3` | `VERIFIED` | `src/alta_personas/modules/personas/infrastructure/tabla_personas.py:9-20`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:42-56`, `src/alta_personas/modules/personas/domain/persona.py:57-63`, `src/alta_personas/shared/web/problem.py:54-63` | `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_documento_duplicado_lanza_error`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_duplicado_responde_409`, `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_secuencia_conserva_primera_alta`, `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_mismo_numero_con_tipos_distintos_no_es_duplicado` | — |
| `REQ-01.4` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:61-66`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:42-64` | `tests/integration/test_cr_findings.py::TestCR13UnitPostconditions::test_duplicado_conserva_primera_fila`, `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_secuencia_conserva_primera_alta` | — |
| `REQ-01.5` | `VERIFIED` | `src/alta_personas/modules/personas/presentation/router.py:34-198`, `src/alta_personas/modules/personas/presentation/schemas.py:19-94`, `src/alta_personas/modules/personas/domain/persona.py:48-83`, `src/alta_personas/modules/personas/application/alta_persona.py:41-45`, `src/alta_personas/shared/web/problem.py:54-63` | `tests/unit/test_persona_dominio.py::TestExigirMayoriaDeEdad::test_nacido_29_febrero_cumple_1_marzo`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_entrada_invalida_responde_422`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_menor_de_edad_responde_422`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_content_type_ausente_responde_422`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_query_param_responde_422`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_claves_duplicadas_responde_422`, `tests/properties/test_persona_alta_pbt.py::TestProp03MayoriaEdad::test_umbral_de_mayoria_de_edad`, `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_familias_invalidas_no_mutan_ni_reflejan` | — |
| `REQ-01.6` | `VERIFIED` | `src/alta_personas/modules/personas/presentation/router.py:135-198`, `src/alta_personas/modules/personas/application/alta_persona.py:41-66` | `tests/properties/test_persona_alta_pbt.py::TestProp03MayoriaEdad::test_umbral_de_mayoria_de_edad`, `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_familias_invalidas_no_mutan_ni_reflejan` | — |
| `REQ-01.7` | `VERIFIED` | `src/alta_personas/modules/personas/presentation/router.py:39-197`, `src/alta_personas/shared/web/problem.py:28-63`, `src/alta_personas/modules/personas/domain/persona.py:48-54` | `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_familias_invalidas_no_mutan_ni_reflejan`, `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores` | — |
| `REQ-01.8` | `VERIFIED` | `src/alta_personas/shared/web/correlation.py:93-105`, `src/alta_personas/shared/web/correlation.py:148-153`, `src/alta_personas/shared/web/problem.py:87-97`, `src/alta_personas/shared/db.py:49-55`, `src/alta_personas/modules/personas/domain/persona.py:43-45` | `tests/unit/test_persona_dominio.py::TestPersona::test_repr_no_contiene_datos_personales`, `tests/integration/test_persona_alta_api.py::TestLogsSinDatos::test_log_no_contiene_datos_personales`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_falla_inesperada_revierte_y_responde_500_seguro`, `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores` | — |
| `REQ-01.9` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:28-104`, `src/alta_personas/shared/web/correlation.py:76-91`, `src/alta_personas/modules/personas/presentation/router.py:39-197` | `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_datos_no_aparecen_en_error_409`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_falla_inesperada_revierte_y_responde_500_seguro`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_404_no_refleja_query_ni_headers`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_405_no_refleja_datos`, `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores` | — |
| `REQ-01.10` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:28-48`, `src/alta_personas/shared/web/correlation.py:49-57` | `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores` | — |
| `REQ-01.11` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:87-104`, `src/alta_personas/shared/web/correlation.py:49-75`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:45-56` | `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_falla_inesperada_revierte_y_responde_500_seguro`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_integrity_error_de_clave_primaria_responde_500_y_no_agrega_fila` | — |
| `REQ-01.12` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:61-66`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:62-64` | `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_error_no_persiste`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_falla_inesperada_revierte_y_responde_500_seguro`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_integrity_error_de_clave_primaria_responde_500_y_no_agrega_fila` | — |
| `REQ-01.13` | `PARTIAL` | `src/alta_personas/main.py:6-6`, `src/alta_personas/app.py:65-73` | `tests/integration/test_asgi_operational.py::test_comando_uvicorn_sirve_sin_logs_de_acceso_ni_telemetria_externa` | Falta el archivo de configuración de despliegue docs/uvicorn-command.md indicado en design.md §2 y §5; al ejecutar pytest, la prueba operacional test_comando_uvicorn_sirve_sin_logs_de_acceso_ni_telemetria_externa falla con FileNotFoundError al intentar leer docs/uvicorn-command.md. |

## 4. Propiedades de correctitud
| Propiedad | Estado | Tests | Notas |
| :---: | :---: | :--- | :--- |
| `PROP-01` | `WEAK` | `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_alta_valida_ida_y_vuelta`, `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_limite_bisiesto_no_incluye_adulto_del_dia_siguiente` | La estrategia es más estrecha que la declarada en design.md: _texto_persona() (líneas 82-85) excluye categoría Unicode 'Z' en el primer carácter (nunca genera nombres/apellidos con espacios iniciales aunque el contrato exige guardarlos sin recortar); _email() (líneas 122-130) restringe el alfabeto a un subconjunto ASCII en lugar de \A[^@\s]+@[^@\s]+\Z y alcanza máximo 253 code points (126+1+126) en vez de 254; ClockFijo (líneas 28-35) fija la hora en 00:00:00Z en lugar de cubrir instantes UTC arbitrarios. |
| `PROP-02` | `WEAK` | `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_secuencia_conserva_primera_alta`, `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_mismo_numero_con_tipos_distintos_no_es_duplicado` | La invariante del modelo de primera escritura es correcta, pero reutiliza _texto_persona() y _email() con el mismo recorte de dominio que PROP-01, y _documentos_prop02() (líneas 107-119) genera siempre un pool de 2 a 4 documentos (nunca tamaño 1 como declara design.md). |
| `PROP-03` | `VERIFIED` | `tests/properties/test_persona_alta_pbt.py::TestProp03MayoriaEdad::test_umbral_de_mayoria_de_edad` | Usa oráculo independiente _umbral_mayoria (líneas 62-70), cubre el rango completo de Hoy (1950-01-01 a 2100-12-31) y fecha_nacimiento (1900-01-01 a 9999-12-31) más frontera ±3 días, e incluye los 5 @example requeridos (aunque ClockFijo usa hora fija 00:00:00Z). |
| `PROP-04` | `WEAK` | `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_familias_invalidas_no_mutan_ni_reflejan` | En _solicitud_invalida (línea 568), cualquier texto vacío o solo blancos se reemplaza por f'{marcador}\x00', por lo que nunca se prueban cadenas vacías ni solo blancos; las líneas 570, 574, 576 y 578 concatenan el marcador de 35 caracteres al valor inválido, impidiendo probar fechas inválidas de 10 caracteres, documentos cortos/con salto de línea o emails inválidos con '@' de hasta 254 caracteres; no_objeto (línea 591) no incluye el marcador; content_type_invalido solo agrega 'text/<minúsculas>' y faltan los @example de 'dni' en minúsculas y salto de línea final en numero_documento. |
| `PROP-05` | `WEAK` | `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores` | Si bien captura todos los LogRecord en nivel DEBUG y verifica propagate/handlers de alta_personas.*, los datos enviados para el caso válido/duplicado (nombre, apellido, email y fecha_nacimiento=1900-01-01), menor (documento_menor fijo y _caso_menor solo desde hoy.year-17) e inválido (payload base fijo + estrategia recortada de PROP-04) no se generan con las estrategias de PROP-01 y PROP-03 como declara design.md. |

## 5. Hallazgos
### [CRITICAL] `GK-TRACE-001` — Cláusula REQ-01.13 en estado PARTIAL
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `REQ-01.13`
- **Ubicación**: `spec`
- **Evidencia**: Falta el archivo de configuración de despliegue docs/uvicorn-command.md indicado en design.md §2 y §5; al ejecutar pytest, la prueba operacional test_comando_uvicorn_sirve_sin_logs_de_acceso_ni_telemetria_externa falla con FileNotFoundError al intentar leer docs/uvicorn-command.md.
- **Remediación**: Implementar la cláusula y agregar un test que falle si se rompe.

### [HIGH] `GK-PROP-001` — Propiedad PROP-01 en estado WEAK
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `PROP-01`
- **Ubicación**: `spec`
- **Evidencia**: La estrategia es más estrecha que la declarada en design.md: _texto_persona() (líneas 82-85) excluye categoría Unicode 'Z' en el primer carácter (nunca genera nombres/apellidos con espacios iniciales aunque el contrato exige guardarlos sin recortar); _email() (líneas 122-130) restringe el alfabeto a un subconjunto ASCII en lugar de \A[^@\s]+@[^@\s]+\Z y alcanza máximo 253 code points (126+1+126) en vez de 254; ClockFijo (líneas 28-35) fija la hora en 00:00:00Z en lugar de cubrir instantes UTC arbitrarios.
- **Remediación**: Escribir o reforzar el test de propiedad con generadores del dominio declarado.

### [HIGH] `GK-PROP-002` — Propiedad PROP-02 en estado WEAK
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `PROP-02`
- **Ubicación**: `spec`
- **Evidencia**: La invariante del modelo de primera escritura es correcta, pero reutiliza _texto_persona() y _email() con el mismo recorte de dominio que PROP-01, y _documentos_prop02() (líneas 107-119) genera siempre un pool de 2 a 4 documentos (nunca tamaño 1 como declara design.md).
- **Remediación**: Escribir o reforzar el test de propiedad con generadores del dominio declarado.

### [HIGH] `GK-PROP-003` — Propiedad PROP-04 en estado WEAK
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `PROP-04`
- **Ubicación**: `spec`
- **Evidencia**: En _solicitud_invalida (línea 568), cualquier texto vacío o solo blancos se reemplaza por f'{marcador}\x00', por lo que nunca se prueban cadenas vacías ni solo blancos; las líneas 570, 574, 576 y 578 concatenan el marcador de 35 caracteres al valor inválido, impidiendo probar fechas inválidas de 10 caracteres, documentos cortos/con salto de línea o emails inválidos con '@' de hasta 254 caracteres; no_objeto (línea 591) no incluye el marcador; content_type_invalido solo agrega 'text/<minúsculas>' y faltan los @example de 'dni' en minúsculas y salto de línea final en numero_documento.
- **Remediación**: Escribir o reforzar el test de propiedad con generadores del dominio declarado.

### [HIGH] `GK-PROP-004` — Propiedad PROP-05 en estado WEAK
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `PROP-05`
- **Ubicación**: `spec`
- **Evidencia**: Si bien captura todos los LogRecord en nivel DEBUG y verifica propagate/handlers de alta_personas.*, los datos enviados para el caso válido/duplicado (nombre, apellido, email y fecha_nacimiento=1900-01-01), menor (documento_menor fijo y _caso_menor solo desde hoy.year-17) e inválido (payload base fijo + estrategia recortada de PROP-04) no se generan con las estrategias de PROP-01 y PROP-03 como declara design.md.
- **Remediación**: Escribir o reforzar el test de propiedad con generadores del dominio declarado.

### [CRITICAL] `AGY-FUNC-001` — Falta configuración de despliegue docs/uvicorn-command.md y falla prueba operacional
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `REQ-01.13`
- **Ubicación**: `tests/integration/test_asgi_operational.py` (líneas `18-24`)
- **Evidencia**: REQ-01.13 exige que la configuración de despliegue y una prueba operacional verifiquen el inicio del servidor ASGI con access log y telemetría externa deshabilitados, y design.md §2 lista docs/uvicorn-command.md. En el repositorio clean-room docs/ solo contiene docs/api/openapi.yaml, por lo que al ejecutar uv run pytest tests/integration/test_asgi_operational.py falla en línea 21 con FileNotFoundError: '/tmp/sfgf-cleanroom-nsd7jn0h/docs/uvicorn-command.md'.
- **Remediación**: Crear y versionar docs/uvicorn-command.md documentando el comando de arranque `uvicorn alta_personas.main:app --no-access-log` y la deshabilitación de telemetría externa según design.md §2 y §5, verificando que test_comando_uvicorn_sirve_sin_logs_de_acceso_ni_telemetria_externa pase.

### [HIGH] `AGY-FUNC-002` — Estrategia de PROP-04 más estrecha que el dominio declarado en design.md (WEAK)
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `PROP-04`
- **Ubicación**: `tests/properties/test_persona_alta_pbt.py` (líneas `384-423,566-578`)
- **Evidencia**: En _solicitud_invalida (líneas 566-568), los casos de nombre/apellido vacío o solo blancos cumplen `not texto.strip()` y se reemplazan por `f"{marcador}\x00"`, impidiendo probar strings vacíos o de solo blancos en PROP-04; además texto_control (389-393) solo inyecta \x00. En las líneas 570-578 se concatena el marcador de 35 caracteres a numero_documento, fecha_nacimiento y email, lo que impide generar documentos inválidos cortos (p. ej. '0123456', '12345678\n', pasaportes en minúscula excluidos además por isalnum() en línea 399), fechas con salto de línea final o emails inválidos con espacios o doble '@'. content_type_invalido (420-422) solo genera 'text/{sufijo}' en minúsculas en lugar de st.text filtrado por §1.1, y faltan los @example declarados en design.md §4 ('dni', '12345678\n').
- **Remediación**: Ajustar _mutaciones_invalidas y _solicitud_invalida para que las mutaciones envíen los valores inválidos reales (string vacío, solo blancos, otras categorías C*, documentos cortos/en minúscula/con salto de línea, emails inválidos por espacio o doble '@', content types arbitrarios), apoyándose en el marcador ya presente en los campos válidos de la solicitud cuando el valor mutado no lo admita, y agregar los @example declarados en design.md §4.

### [HIGH] `AGY-FUNC-003` — Estrategia de PROP-01 más estrecha que el dominio declarado en design.md (WEAK)
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `PROP-01`
- **Ubicación**: `tests/properties/test_persona_alta_pbt.py` (líneas `82-85,122-130`)
- **Evidencia**: _texto_persona() (líneas 82-85) genera el primer carácter con `st.characters(exclude_categories=("C", "Z"))`, excluyendo espacios iniciales válidos (p. ej. ' Juan') pese a que requirements.md §1.1 y design.md §4 exigen st.text(1..100) sobre exclude_categories=("C",) filtrando solo los isspace() y preservarlos sin recortar. Asimismo, _email() (líneas 122-130) restringe las partes a un subconjunto ASCII en lugar de caracteres Unicode sin '@' ni espacios y alcanza a lo sumo 253 code points (126+1+126) en lugar de 254.
- **Remediación**: Definir _texto_persona() con st.text(alphabet=st.characters(exclude_categories=("C",)), min_size=1, max_size=100).filter(lambda s: not s.isspace()) y ampliar _email() para cubrir partes no vacías sin '@' ni espacios Unicode hasta longitud total de 254 code points.

### [MEDIUM] `AGY-FUNC-004` — Validación de Content-Type rechaza parámetros con quoted-string válidos según HTTP
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `REQ-01.5`
- **Ubicación**: `src/alta_personas/modules/personas/presentation/router.py` (líneas `74-94`)
- **Evidencia**: requirements.md §1.1 y design.md §3.2 establecen que en Content-Type 'parámetros sintácticamente válidos se ignoran'. En _validar_content_type (líneas 81-87), `param_ptn = re.compile(f"^{tchar}+={tchar}+$")` exige que el valor del parámetro sea un token sin comillas, por lo que un header HTTP sintácticamente válido como `application/json; charset="utf-8"` es rechazado con 422.
- **Remediación**: Permitir valores de parámetro con formato HTTP token o quoted-string en _validar_content_type dentro de router.py.

### [MEDIUM] `AGY-FUNC-005` — Faltan pruebas concretas de precedencia 422 vs 409 y de error de arranque AP_DATABASE_URL
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `REQ-01.5`
- **Ubicación**: `tests/integration/test_persona_alta_api.py` (líneas `133-172`)
- **Evidencia**: design.md §4 enumera pruebas concretas de precedencia (Entrada inválida + Documento duplicado responde 422; menor de edad + Documento duplicado responde 422) y pruebas de arranque con AP_DATABASE_URL inválido (prefijo distinto de 'sqlite:' y URL con formato de credenciales 'sqlite://usuario:MRK…@host/x') sin exponer el valor en la excepción ni en logs. Ninguno de estos escenarios tiene un test en tests/.
- **Remediación**: Agregar tests de integración para verificar la precedencia 422 sobre 409 (entrada inválida y menor de edad con documento ya registrado) y tests unitarios/de integración para crear_engine/Settings con AP_DATABASE_URL inválido verificando que el valor marcado no aparezca en la excepción ni en los logs.

### [LOW] `AGY-FUNC-006` — Field(pattern=...) en fecha_nacimiento usa '$' en lugar de '\A...\Z'
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `REQ-01.5`
- **Ubicación**: `src/alta_personas/modules/personas/presentation/schemas.py` (líneas `28`)
- **Evidencia**: En schemas.py línea 28 se declara `Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")`. Aunque el validador posterior con date.fromisoformat rechaza un salto de línea final, el patrón regex con '$' incumple la convención de design.md §3.2 y security-policies.md §3.1 de evitar '^...$' en favor de re.fullmatch o '\A...\Z'.
- **Remediación**: Reemplazar `pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$"` por `re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", v)` o `r"\A[0-9]{4}-[0-9]{2}-[0-9]{2}\Z"`.

### [HIGH] `AGY-QUAL-001` — Test de log 500 no provoca un 500 y acepta 201 o 422
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `REQ-01.11`
- **Ubicación**: `tests/integration/test_cr_findings.py` (líneas `448-505`)
- **Evidencia**: TestCR05LogOn500.test_500_emite_log_con_correlation_id está marcado con @pytest.mark.req('FEAT-000:REQ-01.11') y documenta probar excepciones no controladas, pero en las líneas 474-490 envía un payload válido normal y afirma `assert response.status_code in [201, 422]`, sin forzar ningún error 500.
- **Remediación**: Forzar una excepción no controlada durante la petición (por ejemplo, con monkeypatch sobre el caso de uso y TestClient(app, raise_server_exceptions=False)), verificar status_code == 500 y comprobar que el LogRecord de error incluye correlation_id y exc_class sin el mensaje de la excepción ni PII.

### [HIGH] `AGY-QUAL-002` — Aserción debilitada acepta 422 ante una entrada válida en BD vacía
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `testing-tdd.md §3.4`
- **Ubicación**: `tests/integration/test_persona_alta_api.py` (líneas `624-649`)
- **Evidencia**: test_crear_app_lifespan_crea_tablas crea una BD SQLite en memoria nueva, envía un payload válido y afirma `assert response.status_code in [201, 422]  # 422 si ya existe` (línea 648). En una BD nueva debe responder 201 (y un duplicado sería 409, no 422), por lo que la aserción oculta fallos de validación.
- **Remediación**: Cambiar la aserción de la línea 648 a `assert response.status_code == 201`.

### [HIGH] `AGY-QUAL-003` — Aserción debilitada acepta 422 para ruta /personas/ que debe ser 404
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `testing-tdd.md §3.4`
- **Ubicación**: `tests/integration/test_cr_findings.py` (líneas `752-775`)
- **Evidencia**: test_404_no_refleja_query_ni_headers envía POST /personas/?secreto=... y afirma `assert response.status_code in [404, 422]` (línea 770), debilitando el contrato de design.md §3.2 que exige redirect_slashes=False y respuesta 404 RECURSO_NO_ENCONTRADO.
- **Remediación**: Exigir `assert response.status_code == 404` y verificar `response.json()['code'] == 'RECURSO_NO_ENCONTRADO'`.

### [HIGH] `AGY-QUAL-004` — Test test_alta_persona_error_revierte no verifica la reversión
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `testing-tdd.md §3.2`
- **Ubicación**: `tests/unit/test_alta_persona_servicio.py` (líneas `157-172`)
- **Evidencia**: test_alta_persona_error_revierte dice verificar que AltaPersona llama a revertir si falla confirmar, pero tras parchar `confirmar` solo comprueba `with pytest.raises(RuntimeError): servicio.ejecutar(...)` sin verificar que `revertir` fue llamado ni que la sesión quedó sin filas.
- **Remediación**: Envolver o espiar `repositorio.revertir` y afirmar `revertir.call_count == 1` y que el conteo en la tabla `personas` es 0.

### [HIGH] `AGY-QUAL-005` — Estrategia de PROP-04 omite cadenas vacías/blancos y enmascara mutaciones con el sufijo marcador
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `PROP-04`
- **Ubicación**: `tests/properties/test_persona_alta_pbt.py` (líneas `374-670`)
- **Evidencia**: En _solicitud_invalida (línea 568), cuando texto es vacío o solo blancos se asigna `f'{marcador}\x00'`, por lo que nunca se envían `''` ni solo espacios. Además, las líneas 570, 574, 576 y 578 concatenan `marcador` (35 chars) a tipo_documento, numero_documento, fecha_nacimiento y email, impidiendo probar fechas inválidas de 10 chars, números de documento cortos o con '\n', e emails con '@' inválidos <=254 chars; `no_objeto` (línea 591) no incluye marcador; y faltan los @example requeridos en design.md.
- **Remediación**: Enviar `''` y `texto_blanco` sin reemplazarlos por `\x00` (colocando el marcador en otro campo o header), generar mutaciones de fecha_nacimiento, numero_documento y email sin alterar su longitud/formato con sufijos fijos cuando se prueban rechazos semánticos, incluir `marcador` en `no_objeto` (p. ej. lista/string con marcador) y agregar los `@example` de 'dni' y salto de línea final.

### [HIGH] `AGY-QUAL-006` — Estrategias de PROP-01 y PROP-02 estrechan texto, email y pool respecto a design.md
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `PROP-01`
- **Ubicación**: `tests/properties/test_persona_alta_pbt.py` (líneas `82-135`)
- **Evidencia**: _texto_persona() (líneas 82-85) excluye categoría Unicode 'Z' en el primer carácter (impidiendo espacios iniciales válidos); _email() (líneas 122-130) limita el alfabeto a un subconjunto ASCII y su largo máximo a 253 (126+1+126) en lugar de 254; _documentos_prop02() (líneas 107-119) genera siempre de 2 a 4 documentos en lugar de 1 a 4; ClockFijo (líneas 28-35) siempre devuelve 00:00:00Z.
- **Remediación**: Permitir espacios iniciales en _texto_persona() filtrando solo `!s.isspace()`, generar _email() sobre caracteres válidos según \A[^@\s]+@[^@\s]+\Z hasta 254 code points totales, permitir pool de tamaño 1 en PROP-02 (o cubrirlo explícitamente) e inyectar instantes UTC con hora variable en ClockFijo.

### [HIGH] `AGY-QUAL-007` — PROP-05 usa plantillas fijas en lugar de las estrategias de PROP-01 y PROP-03
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `PROP-05`
- **Ubicación**: `tests/properties/test_persona_alta_pbt.py` (líneas `691-761`)
- **Evidencia**: test_datos_personales_fuera_de_logs_y_errores (líneas 723-761) fija nombre, apellido, email con plantillas fijas, fecha_nacimiento=1900-01-01 para válido/duplicado y documento_menor hardcoded, mientras _caso_menor (línea 695) solo genera años desde hoy.year - 17, dejando fuera de PROP-05 el espacio completo de PROP-01 y PROP-03.
- **Remediación**: Componer los datos de PROP-05 usando generadores de PROP-01 y PROP-03 con marcadores inyectados dentro de las longitudes permitidas y cubrir menores nacidos en `hoy.year - 18`.

### [HIGH] `AGY-QUAL-008` — Falta docs/uvicorn-command.md y la prueba operacional ASGI falla
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `REQ-01.13`
- **Ubicación**: `tests/integration/test_asgi_operational.py` (líneas `17-24`)
- **Evidencia**: Al ejecutar `uv run pytest tests/integration/`, test_comando_uvicorn_sirve_sin_logs_de_acceso_ni_telemetria_externa falla con `FileNotFoundError: .../docs/uvicorn-command.md`. Aunque design.md línea 38 declara `docs/uvicorn-command.md` para REQ-01.13, el archivo no existe en `docs/`.
- **Remediación**: Versionar `docs/uvicorn-command.md` con el comando `uvicorn alta_personas.main:app --no-access-log` y la declaración de telemetría externa deshabilitada según design.md.

### [LOW] `AGY-QUAL-009` — Set claves_vistas compartido entre objetos JSON en _parsear_json_sin_duplicados
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `design.md §3.2`
- **Ubicación**: `src/alta_personas/modules/personas/presentation/router.py` (líneas `111-122`)
- **Evidencia**: En _parsear_json_sin_duplicados, `claves_vistas` se define fuera de `detectar_duplicados`, por lo que se comparte entre todos los objetos JSON anidados o elementos de lista que invocan `object_pairs_hook` en una misma llamada.
- **Remediación**: Mover `claves_vistas: set[str] = set()` dentro de `detectar_duplicados` para que la unicidad de claves se evalúe por cada objeto JSON.

### [LOW] `AGY-QUAL-010` — Código muerto inalcanzable en alta_persona y logger sin uso
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `design.md §3.2`
- **Ubicación**: `src/alta_personas/modules/personas/presentation/router.py` (líneas `153-197`)
- **Evidencia**: La comprobación `if len(body) > _MAX_CUERPO` (líneas 154-161) es inalcanzable porque MiddlewareCorrelacion rechaza cuerpos > 8192 bytes antes del enrutamiento; el `except ValueError` de `date.fromisoformat` (líneas 190-197) también es inalcanzable porque EntradaAltaPersona ya valida la fecha con `date.fromisoformat`; y `logger` en la línea 22 no se usa.
- **Remediación**: Eliminar el `logger` sin uso y las ramas muertas redundantes en `alta_persona` (o mantener solo la conversión directa tras la validación de `EntradaAltaPersona`).

### [LOW] `AGY-QUAL-011` — Expresión regular de fecha_nacimiento usa $ en vez de \Z
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `security-policies.md §3.1`
- **Ubicación**: `src/alta_personas/modules/personas/presentation/schemas.py` (líneas `28-28`)
- **Evidencia**: La línea 28 define `Field(pattern=r'^[0-9]{4}-[0-9]{2}-[0-9]{2}$')`. Aunque `validar_fecha_nacimiento` luego rechaza saltos de línea finales con `date.fromisoformat`, usar `$` incumple la convención de security-policies.md §3.1 (`\A...\Z` / `fullmatch`).
- **Remediación**: Reemplazar el patrón por `r'\A[0-9]{4}-[0-9]{2}-[0-9]{2}\Z'`.

### [HIGH] `AGY-SEC-001` — Falta docs/uvicorn-command.md para verificar desactivación de access log ASGI
- **Dimensión**: `SECURITY` · **Regla o requisito**: `security-policies.md#3-defectos-recurrentes`
- **Ubicación**: `tests/integration/test_asgi_operational.py` (líneas `17-24`)
- **Evidencia**: Al ejecutar uv run pytest tests/integration/test_asgi_operational.py, test_comando_uvicorn_sirve_sin_logs_de_acceso_ni_telemetria_externa falla en la línea 21 con FileNotFoundError: '/tmp/sfgf-cleanroom-nsd7jn0h/docs/uvicorn-command.md' no existe (docs/ solo contiene api/openapi.yaml), impidiendo verificar la configuración operacional de REQ-01.13.
- **Remediación**: Incluir docs/uvicorn-command.md versionado con el comando 'uvicorn alta_personas.main:app --no-access-log' y sin telemetría externa para que la verificación operacional de REQ-01.13 se ejecute y pase.

### [MEDIUM] `AGY-SEC-002` — JSON profundamente anidado dentro de 8192 bytes provoca RecursionError y 500
- **Dimensión**: `SECURITY` · **Regla o requisito**: `security-policies.md#2-controles-obligatorios-en-código`
- **Ubicación**: `src/alta_personas/modules/personas/presentation/router.py` (líneas `122-172`)
- **Evidencia**: En _parsear_json_sin_duplicados (línea 122) se llama a json.loads sin limitar profundidad y alta_persona (línea 165) solo captura (json.JSONDecodeError, ValueError). Un cuerpo JSON válido en tamaño (<= 8192 bytes) con más de 1000 niveles de anidamiento dispara RecursionError en json.loads y provoca 500 ERROR_INTERNO en lugar de 422 ENTRADA_INVALIDA.
- **Remediación**: Agregar RecursionError a la tupla de excepciones capturadas en el bloque try/except de router.py línea 165 para devolver 422 ENTRADA_INVALIDA mediante crear_respuesta_error.
