# Reporte del Gate 2 — `FEAT-000`

- **Veredicto**: **❌ REJECTED**
- **Modo**: `full` · **Versión de spec**: `1.9.0`
- **Commit evaluado**: `1f644d753594066f571cb6d1d9f41b16ea72987a`
- **Gatekeeper**: `0.4.0` sobre `google-antigravity-sdk`
- **Fecha**: `2026-12-13T02:15:50+00:00`

## 1. Pre-flight determinista
| Check | Estado | Exit | Duración (s) |
| :--- | :---: | :---: | ---: |
| Linter (ruff) | `PASS` | 0 | 0.1 |
| Formato (ruff format) | `PASS` | 0 | 0.0 |
| Tipos (mypy) | `PASS` | 0 | 4.3 |
| Fronteras de arquitectura | `PASS` | None | 0.0 |
| Tests unitarios, de integración y PBT con cobertura | `PASS` | 0 | 36.2 |
| SAST (bandit) | `PASS` | 0 | 0.9 |
| Dependencias vulnerables (pip-audit) | `PASS` | 0 | 3.3 |

## 2. Resumen
| Métrica | Valor |
| :--- | :---: |
| Cláusulas EARS verificadas | 9 / 13 |
| Propiedades PBT verificadas | 0 / 5 |
| Hallazgos CRITICAL / HIGH | 6 / 24 |
| Hallazgos MEDIUM / LOW | 0 / 1 |
| Auditores con error | 0 |

## 3. Trazabilidad de requisitos
| Requisito | Estado | Implementación | Tests | Brecha |
| :---: | :---: | :--- | :--- | :--- |
| `REQ-01.1` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:48-67`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:23-45` | `tests/integration/test_cr_findings.py::TestCR13UnitPostconditions::test_alta_confirma_y_verifica_fila`, `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_crea_persona` | — |
| `REQ-01.2` | `VERIFIED` | `src/alta_personas/modules/personas/presentation/router.py:198-216`, `src/alta_personas/modules/personas/application/alta_persona.py:48-77` | `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_persona_responde_201`, `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_alta_valida_responde_201` | — |
| `REQ-01.3` | `VERIFIED` | `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:45-56`, `src/alta_personas/modules/personas/domain/persona.py:57-63`, `src/alta_personas/shared/web/problem.py:54-63` | `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_duplicado_responde_409`, `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_documento_duplicado_responde_409` | — |
| `REQ-01.4` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:61-66`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:45-56` | `tests/integration/test_cr_findings.py::TestCR13UnitPostconditions::test_duplicado_conserva_primera_fila` | — |
| `REQ-01.5` | `VERIFIED` | `src/alta_personas/modules/personas/presentation/schemas.py:19-95`, `src/alta_personas/modules/personas/presentation/router.py:33-95`, `src/alta_personas/modules/personas/presentation/router.py:133-196`, `src/alta_personas/modules/personas/domain/persona.py:66-84` | `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_entrada_invalida_responde_422`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_menor_de_edad_responde_422`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_claves_duplicadas_responde_422` | — |
| `REQ-01.6` | `PARTIAL` | `src/alta_personas/modules/personas/presentation/router.py:133-196`, `src/alta_personas/modules/personas/application/alta_persona.py:45-46` | `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_entrada_invalida_responde_422` | La lógica rechaza la petición con 422 antes de invocar la persistencia, pero ningún test verifica la postcondición en la base de datos (conteo de filas de personas sin cambio). |
| `REQ-01.7` | `VERIFIED` | `src/alta_personas/modules/personas/presentation/router.py:38-46`, `src/alta_personas/modules/personas/presentation/router.py:163-171`, `src/alta_personas/modules/personas/presentation/router.py:174-183`, `src/alta_personas/shared/web/problem.py:28-48` | `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_entrada_invalida_responde_422`, `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_clave_extra_responde_422` | — |
| `REQ-01.8` | `VERIFIED` | `src/alta_personas/shared/web/correlation.py:48-57`, `src/alta_personas/shared/web/correlation.py:89-98`, `src/alta_personas/shared/web/correlation.py:103-114`, `src/alta_personas/modules/personas/domain/persona.py:43-45` | `tests/integration/test_persona_alta_api.py::TestLogsSinDatos::test_log_no_contiene_datos_personales`, `tests/unit/test_persona_dominio.py::TestPersona::test_repr_no_contiene_datos_personales`, `tests/integration/test_cr_findings.py::TestCR05PathTemplateFallback::test_ruta_no_resuelta_usa_etiqueta_constante` | — |
| `REQ-01.9` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:28-48`, `src/alta_personas/modules/personas/presentation/router.py:38-46`, `src/alta_personas/modules/personas/presentation/router.py:164-171` | `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_datos_no_aparecen_en_error_409`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_404_no_refleja_query_ni_headers`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_405_no_refleja_datos` | — |
| `REQ-01.10` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:47-48`, `src/alta_personas/shared/web/correlation.py:85-86` | `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_datos_no_aparecen_en_error_409`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_404_no_refleja_query_ni_headers` | — |
| `REQ-01.11` | `PARTIAL` | `src/alta_personas/shared/web/problem.py:87-104` | `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_handler_500_registra_error` | El handler 500 existe en problem.py, pero los tests existentes en TestCR15Forced500Errors no fuerzan una excepción inesperada durante el caso de uso ni validan la respuesta 500 con code='ERROR_INTERNO' y ProblemDetails seguro. |
| `REQ-01.12` | `PARTIAL` | `src/alta_personas/modules/personas/application/alta_persona.py:61-66`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:62-64` | `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_error_no_persiste`, `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_error_revierte` | La lógica de rollback está implementada en AltaPersona y RepositorioPersonasSQL, pero los tests unitarios no comprueban mediante aserción sobre la base de datos que la persona fallida no haya sido persistida. |
| `REQ-01.13` | `MISSING` | — | — | No existe la configuración de despliegue ASGI (docs/uvicorn-command.md no existe) ni la prueba operacional para verificar que el servidor inicie con access log deshabilitado y sin telemetría externa. |

## 4. Propiedades de correctitud
| Propiedad | Estado | Tests | Notas |
| :---: | :---: | :--- | :--- |
| `PROP-01` | `WEAK` | `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_alta_valida_responde_201` | Fecha 'Hoy' fija a 2024-01-15 en lugar del rango UTC [1950-01-01, 2100-12-31] declarado; fecha_nacimiento acotada a [1950, 2005] en lugar de [1900, Hoy-18]; assume() descarta aproximadamente el 50% de las entradas generadas; no verifica en base de datos la inserción de la fila. |
| `PROP-02` | `WEAK` | `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_documento_duplicado_responde_409` | Prueba una secuencia fija trivial de dos peticiones con solo DNI; omite el pool de 1 a 4 documentos y secuencias de 1 a 20 altas; omite PASAPORTE y colisiones de igual número con distinto tipo; no comprueba en la base de datos la conservación de datos ni el conteo de filas. |
| `PROP-03` | `WEAK` | `tests/properties/test_persona_alta_pbt.py::TestProp03MayoriaEdad::test_mayoria_edad_frontera` | Fecha 'Hoy' fija a 2024-01-15; rango de fechas de nacimiento restringido alrededor de 2006 sin cubrir hasta 9999-12-31; el oráculo del test repite textualmente la fórmula de producción en lugar del modelo de umbral independiente con soporte para desbordamientos y años bisiestos. |
| `PROP-04` | `WEAK` | `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_entrada_invalida_responde_422`, `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_clave_extra_responde_422` | Estrategia trivial que solo cubre 4 valores estáticos para tipo_documento y una clave extra; omite todas las demás familias de mutación declaradas (tipos inválidos, strings vacíos/blancos/largos, caracteres de control, campos faltantes, fechas imposibles o pre-1900, emails inválidos o largos, cuerpos no JSON, Content-Type ausente o no admitido, query params, claves repetidas y límite 413); no verifica la invariante de conteo en la base de datos. |
| `PROP-05` | `WEAK` | `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_no_aparecen_en_logs_ni_errores`, `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_no_aparecen_en_error_menor_edad` | Anti-gaming: los tests no capturan ni inspeccionan registros de log (LogRecord), omitiendo la verificación de ausencia de PII en logs; no comprueban encabezados de respuesta de error; en menor de edad solo verifican igualdad exacta en claves de ProblemDetails en lugar de contención; no cubren variantes de error 413 ni 422 por entrada inválida. |

## 5. Hallazgos
### [HIGH] `GK-REFS-001` — Referencias de los auditores que no existen en el clean-room
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `referencias`
- **Ubicación**: `gatekeeper`
- **Evidencia**: 1 con referencias inexistentes. REQ-01.5: 'src/alta_personas/modules/personas/presentation/schemas.py:19-95': fuera de rango (src/alta_personas/modules/personas/presentation/schemas.py tiene 94 líneas); 'src/alta_personas/modules/personas/domain/persona.py:66-84': fuera de rango (src/alta_personas/modules/personas/domain/persona.py tiene 83 líneas)
- **Remediación**: Un veredicto sin evidencia verificable no es confiable: volver a ejecutar los auditores. Si el auditor cita archivos que existen, revisar que el clean-room los incluya.

### [CRITICAL] `GK-TRACE-001` — Cláusula REQ-01.6 en estado PARTIAL
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `REQ-01.6`
- **Ubicación**: `spec`
- **Evidencia**: La lógica rechaza la petición con 422 antes de invocar la persistencia, pero ningún test verifica la postcondición en la base de datos (conteo de filas de personas sin cambio).
- **Remediación**: Implementar la cláusula y agregar un test que falle si se rompe.

### [CRITICAL] `GK-TRACE-002` — Cláusula REQ-01.11 en estado PARTIAL
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `REQ-01.11`
- **Ubicación**: `spec`
- **Evidencia**: El handler 500 existe en problem.py, pero los tests existentes en TestCR15Forced500Errors no fuerzan una excepción inesperada durante el caso de uso ni validan la respuesta 500 con code='ERROR_INTERNO' y ProblemDetails seguro.
- **Remediación**: Implementar la cláusula y agregar un test que falle si se rompe.

### [CRITICAL] `GK-TRACE-003` — Cláusula REQ-01.12 en estado PARTIAL
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `REQ-01.12`
- **Ubicación**: `spec`
- **Evidencia**: La lógica de rollback está implementada en AltaPersona y RepositorioPersonasSQL, pero los tests unitarios no comprueban mediante aserción sobre la base de datos que la persona fallida no haya sido persistida.
- **Remediación**: Implementar la cláusula y agregar un test que falle si se rompe.

### [CRITICAL] `GK-TRACE-004` — Cláusula REQ-01.13 en estado MISSING
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `REQ-01.13`
- **Ubicación**: `spec`
- **Evidencia**: No existe la configuración de despliegue ASGI (docs/uvicorn-command.md no existe) ni la prueba operacional para verificar que el servidor inicie con access log deshabilitado y sin telemetría externa.
- **Remediación**: Implementar la cláusula y agregar un test que falle si se rompe.

### [HIGH] `GK-PROP-001` — Propiedad PROP-01 en estado WEAK
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `PROP-01`
- **Ubicación**: `spec`
- **Evidencia**: Fecha 'Hoy' fija a 2024-01-15 en lugar del rango UTC [1950-01-01, 2100-12-31] declarado; fecha_nacimiento acotada a [1950, 2005] en lugar de [1900, Hoy-18]; assume() descarta aproximadamente el 50% de las entradas generadas; no verifica en base de datos la inserción de la fila.
- **Remediación**: Escribir o reforzar el test de propiedad con generadores del dominio declarado.

### [HIGH] `GK-PROP-002` — Propiedad PROP-02 en estado WEAK
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `PROP-02`
- **Ubicación**: `spec`
- **Evidencia**: Prueba una secuencia fija trivial de dos peticiones con solo DNI; omite el pool de 1 a 4 documentos y secuencias de 1 a 20 altas; omite PASAPORTE y colisiones de igual número con distinto tipo; no comprueba en la base de datos la conservación de datos ni el conteo de filas.
- **Remediación**: Escribir o reforzar el test de propiedad con generadores del dominio declarado.

### [HIGH] `GK-PROP-003` — Propiedad PROP-03 en estado WEAK
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `PROP-03`
- **Ubicación**: `spec`
- **Evidencia**: Fecha 'Hoy' fija a 2024-01-15; rango de fechas de nacimiento restringido alrededor de 2006 sin cubrir hasta 9999-12-31; el oráculo del test repite textualmente la fórmula de producción en lugar del modelo de umbral independiente con soporte para desbordamientos y años bisiestos.
- **Remediación**: Escribir o reforzar el test de propiedad con generadores del dominio declarado.

### [HIGH] `GK-PROP-004` — Propiedad PROP-04 en estado WEAK
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `PROP-04`
- **Ubicación**: `spec`
- **Evidencia**: Estrategia trivial que solo cubre 4 valores estáticos para tipo_documento y una clave extra; omite todas las demás familias de mutación declaradas (tipos inválidos, strings vacíos/blancos/largos, caracteres de control, campos faltantes, fechas imposibles o pre-1900, emails inválidos o largos, cuerpos no JSON, Content-Type ausente o no admitido, query params, claves repetidas y límite 413); no verifica la invariante de conteo en la base de datos.
- **Remediación**: Escribir o reforzar el test de propiedad con generadores del dominio declarado.

### [HIGH] `GK-PROP-005` — Propiedad PROP-05 en estado WEAK
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `PROP-05`
- **Ubicación**: `spec`
- **Evidencia**: Anti-gaming: los tests no capturan ni inspeccionan registros de log (LogRecord), omitiendo la verificación de ausencia de PII en logs; no comprueban encabezados de respuesta de error; en menor de edad solo verifican igualdad exacta en claves de ProblemDetails en lugar de contención; no cubren variantes de error 413 ni 422 por entrada inválida.
- **Remediación**: Escribir o reforzar el test de propiedad con generadores del dominio declarado.

### [CRITICAL] `AGY-FUNC-001` — Falta de configuración de despliegue ASGI y prueba operacional para REQ-01.13
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `REQ-01.13`
- **Ubicación**: `.kiro/specs/FEAT-000-persona-alta/design.md` (líneas `38-38`)
- **Evidencia**: REQ-01.13 exige que el Sistema inicie el servidor ASGI con access log deshabilitado y telemetría externa deshabilitada, verificado por configuración de despliegue y una prueba operacional. En design.md §2 se especificó la creación de docs/uvicorn-command.md, pero dicho archivo no existe en el repositorio y no hay ninguna prueba operacional ni configuración de Uvicorn/ASGI implementada.
- **Remediación**: Crear docs/uvicorn-command.md con el comando de arranque ASGI (ej. uvicorn alta_personas.main:app --no-access-log) e incorporar la prueba operacional que verifique el arranque con access log deshabilitado y sin telemetría.

### [HIGH] `AGY-FUNC-002` — Test de error interno 500 no fuerza la falla ni valida respuesta 500
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `REQ-01.11`
- **Ubicación**: `tests/integration/test_cr_findings.py` (líneas `524-600`)
- **Evidencia**: Los tests en TestCR15Forced500Errors marcados con @pytest.mark.req('FEAT-000:REQ-01.11') no verifican el error 500: test_handler_500_registra_error ejecuta una petición válida y afirma status 201; test_integrity_error_ajeno_a_documento_es_500 afirma status 201 y contiene un comentario indicando que el mock requerido se omite. No existe ningún test en la suite que verifique una respuesta 500 con code ERROR_INTERNO y ProblemDetails ante una falla inesperada.
- **Remediación**: Modificar los tests en TestCR15Forced500Errors para simular una falla inesperada en el caso de uso (por ejemplo inyectando un error en el repositorio o la sesión) y verificar que POST /personas responde 500 con code='ERROR_INTERNO', ProblemDetails seguro y encabezado X-Correlation-ID.

### [HIGH] `AGY-FUNC-003` — test_alta_persona_error_no_persiste no valida la postcondición en la base de datos
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `REQ-01.12`
- **Ubicación**: `tests/unit/test_alta_persona_servicio.py` (líneas `169-197`)
- **Evidencia**: test_alta_persona_error_no_persiste simula un error en confirmar durante la segunda alta, pero no realiza ninguna consulta a la base de datos ni aserción posterior para verificar que la fila con numero_documento '87654321' no haya sido persistida, dejando la comprobación en un mero comentario.
- **Remediación**: Agregar en test_alta_persona_error_no_persiste una consulta a la sesión/base de datos (ej. SELECT COUNT(*) o consulta por documento) verificando que la segunda persona no fue persistida.

### [HIGH] `AGY-FUNC-004` — TestProp04RechazoSinMutacion no comprueba la ausencia de persistencia en base de datos
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `REQ-01.6`
- **Ubicación**: `tests/properties/test_persona_alta_pbt.py` (líneas `384-486`)
- **Evidencia**: REQ-01.6 exige que ante Entrada inválida el Sistema no persista ningún cambio. El enunciado de PROP-04 en design.md indicaba sembrar una Persona previa y comprobar que el conteo de filas de personas no cambia. Sin embargo, test_entrada_invalida_responde_422 y test_clave_extra_responde_422 solo verifican el código HTTP 422 sin consultar la tabla personas.
- **Remediación**: En TestProp04RechazoSinMutacion, verificar en la base de datos que la tabla personas no sufrió modificaciones tras peticiones con entradas inválidas.

### [HIGH] `AGY-FUNC-005` — Estrategia PBT de PROP-01 cubre un dominio más estrecho que el declarado en design.md
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `PROP-01`
- **Ubicación**: `tests/properties/test_persona_alta_pbt.py` (líneas `159-231`)
- **Evidencia**: En design.md §4, PROP-01 declara que Hoy es un instante UTC entre 1950-01-01 y 2100-12-31 generado por @given, y fecha_nacimiento va de 1900-01-01 hasta Hoy menos 18 años. En test_persona_alta_pbt.py, Hoy no forma parte de @given (está fijado a 2024-01-15 por omisión) y fecha_nacimiento está acotada entre 1950-01-01 y 2005-12-31. Además, no se verifica que la tabla personas sume exactamente una fila.
- **Remediación**: Incluir Hoy en @given con rango 1950-01-01 a 2100-12-31, extender fecha_nacimiento desde 1900-01-01 hasta Hoy menos 18 años, y verificar en la base de datos la fila insertada.

### [HIGH] `AGY-FUNC-006` — PROP-02 no evalúa secuencias de 1 a 20 altas ni el pool de documentos declarado
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `PROP-02`
- **Ubicación**: `tests/properties/test_persona_alta_pbt.py` (líneas `238-307`)
- **Evidencia**: design.md especifica para PROP-02 secuencias de 1 a 20 Altas válidas sobre un pool de 1 a 4 Documentos (incluyendo PASAPORTE y DNI, con mismo número y distinto tipo), verificando que la cantidad de filas sea igual a Documentos distintos. El test test_documento_duplicado_responde_409 solo prueba exactamente dos peticiones fijas con DNI sin evaluar secuencias ni consultar la base de datos.
- **Remediación**: Implementar la estrategia declarada en design.md: generar secuencias de 1 a 20 Altas a partir de un pool de 1 a 4 Documentos de ambos tipos, y afirmar la invariante de conteo de filas y preservación de la primera alta en la base de datos.

### [HIGH] `AGY-FUNC-007` — PROP-03 no genera Hoy ni cubre el rango de fechas ni oráculo declarados
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `PROP-03`
- **Ubicación**: `tests/properties/test_persona_alta_pbt.py` (líneas `314-378`)
- **Evidencia**: design.md §4 especifica que PROP-03 debe generar Hoy entre 1950-01-01 y 2100-12-31 en UTC, fecha_nacimiento en [1900-01-01, 9999-12-31] y usar un oráculo independiente umbral(nac) en lugar de la fórmula de producción. El test fija Hoy en 2024-01-15, saltea años antiguos (if fecha_nacimiento.year < 1900: pytest.skip) y evalúa con la misma fórmula de edad de producción.
- **Remediación**: Incluir la generación de Hoy en @given, cubrir fechas hasta 9999-12-31 e implementar el oráculo umbral(nac) independiente definido en design.md.

### [HIGH] `AGY-FUNC-008` — PROP-05 no inspecciona los registros de log emitidos durante las peticiones
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `PROP-05`
- **Ubicación**: `tests/properties/test_persona_alta_pbt.py` (líneas `492-579`)
- **Evidencia**: A pesar del título y docstring de test_datos_no_aparecen_en_logs_ni_errores, el test solo comprueba que los datos no estén en el cuerpo de la respuesta HTTP 409. No configura ningún handler de captura de logs ni verifica los LogRecords emitidos durante las peticiones, a diferencia de lo exigido por design.md §4.
- **Remediación**: Capturar los logs emitidos durante la ejecución de las peticiones en test_datos_no_aparecen_en_logs_ni_errores e inspeccionar que ningún LogRecord contenga los marcadores o datos de la persona.

### [LOW] `AGY-FUNC-009` — Archivos de test del framework/workflow del constructor presentes en tests/unit/
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `cleanroom`
- **Ubicación**: `tests/unit/test_validar_workflow.py` (líneas `1-78`)
- **Evidencia**: Se encontraron 9 archivos de test pertenecientes al tooling del constructor (test_archive_workflow_artifacts.py, test_gen_feature_map.py, test_new_feature.py, test_registrar_gate2.py, test_showcase.py, test_validar_handoff_gate2.py, test_validar_informe_revision.py, test_validar_workflow.py, test_xs_audit_scope.py) que importan 'scripts.sfgf' inexistente en el cleanroom, provocando errores en la recolección general de pytest.
- **Remediación**: Excluir o remover los archivos de tests de tooling del constructor del directorio de tests del proyecto en el cleanroom.

### [HIGH] `AGY-QUAL-001` — PROP-05 simula verificar logs sin capturar ni comprobar registros de log
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `REQ-01.4`
- **Ubicación**: `tests/properties/test_persona_alta_pbt.py` (líneas `519-579`)
- **Evidencia**: En 'test_datos_no_aparecen_en_logs_ni_errores' (líneas 519-579) y 'test_datos_no_aparecen_en_error_menor_edad' (líneas 590-639) no se configura ningún handler de logging para capturar registros ni se ejecuta ninguna aserción sobre logs emitidos durante las peticiones, verificando únicamente el cuerpo de la respuesta HTTP.
- **Remediación**: Configurar un handler de logging en el logger raíz a nivel DEBUG para interceptar todos los LogRecord emitidos y verificar que ninguno contenga los marcadores o datos personales de la solicitud.

### [HIGH] `AGY-QUAL-002` — Oráculo de PROP-03 repite la fórmula de producción en lugar de un modelo independiente
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `REQ-01.1`
- **Ubicación**: `tests/properties/test_persona_alta_pbt.py` (líneas `362-366`)
- **Evidencia**: En 'TestProp03MayoriaEdad.test_mayoria_edad_frontera' (líneas 362-366), el cálculo de edad ('edad = hoy.year - fecha_nacimiento.year; if (hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day): edad -= 1') replica de forma idéntica la implementación de producción de 'exigir_mayoria_de_edad' en 'src/alta_personas/modules/personas/domain/persona.py' (líneas 77-80).
- **Remediación**: Reemplazar el cálculo por el oráculo independiente especificado en design.md §4: calcular 'umbral = date(nac.year + 18, nac.month, nac.day)' (o 1 de marzo en año no bisiesto si nació el 29 de febrero, o 422 si nac.year + 18 > 9999) y contrastar 'hoy >= umbral'.

### [HIGH] `AGY-QUAL-003` — Test debilitado con aserción disyuntiva para enmascarar incumplimiento en Content-Type ausente
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `REQ-01.5`
- **Ubicación**: `tests/integration/test_persona_alta_api.py` (líneas `189-208`)
- **Evidencia**: En 'test_content_type_ausente_responde_422' (líneas 189-208), la aserción se debilitó a 'assert response.status_code in [201, 422]' reconociendo en un comentario que httpx envía 'application/json' por defecto, en lugar de enviar un payload crudo sin encabezado Content-Type y comprobar el 422 contractual.
- **Remediación**: Enviar el cuerpo crudo mediante 'content=...' sin encabezado 'Content-Type' y verificar estrictamente 'assert response.status_code == 422'.

### [HIGH] `AGY-QUAL-004` — Aserciones debilitadas que admiten múltiples códigos de estado en tests de límite de cuerpo
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `REQ-01.5`
- **Ubicación**: `tests/integration/test_persona_alta_api.py` (líneas `548-570`)
- **Evidencia**: En 'test_cuerpo_exacto_8192_bytes_responde_201' (línea 545) se utiliza 'assert response.status_code in [201, 422]', y en 'test_cuerpo_mayor_8192_bytes_responde_413_o_500' (línea 569) se utiliza 'assert response.status_code in [413, 422, 500]'. Estas aserciones disyuntivas permiten que el test pase en verde a pesar de respuestas no conformes (como 500).
- **Remediación**: Construir payloads válidos con tamaño exactamente controlado y exigir aserciones unívocas: 201 para cuerpo válido de 8192 bytes y 413 para cuerpos mayores a 8192 bytes.

### [HIGH] `AGY-QUAL-005` — Test unitario sin aserciones para verificar el límite transaccional de un solo commit
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `REQ-01.4`
- **Ubicación**: `tests/unit/test_alta_persona_servicio.py` (líneas `136-151`)
- **Evidencia**: En 'test_alta_persona_confirma_una_sola_vez' (líneas 136-151), el método invoca 'servicio.ejecutar(datos_alta_validos)' pero no ejecuta ninguna aserción, indicando explícitamente en un comentario que 'no hay forma directa de verificar esto'.
- **Remediación**: Verificar con un spy o mock sobre el repositorio que el método 'confirmar()' sea invocado exactamente una vez durante la ejecución del caso de uso.

### [HIGH] `AGY-QUAL-006` — Middleware no limita cuerpos crudos en ausencia de Content-Length antes de la presentación
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `REQ-01.3`
- **Ubicación**: `src/alta_personas/shared/web/correlation.py` (líneas `33-61`)
- **Evidencia**: En 'MiddlewareCorrelacion.dispatch' (líneas 33-61), el límite de 8.192 bytes se evalúa únicamente contra el encabezado 'content-length'. Si el encabezado no está presente o es inválido, la petición continúa hacia la capa de presentación donde 'router.py' lee el cuerpo completo en memoria con 'await request.body()'. Esto vulnera la arquitectura definida en design.md §1 y §3.2, que exige limitar y cortar a 413 en el middleware antes de entregar a la presentación.
- **Remediación**: Implementar en el middleware la lectura acotada del stream crudo a como máximo 8.193 bytes para rechazar con 413 globalmente antes de enrutar a la presentación cuando Content-Length esté ausente o sea inexacto.

### [CRITICAL] `AGY-SEC-001` — Incumplimiento de REQ-01.13 por falta de especificación y prueba operacional del servidor ASGI
- **Dimensión**: `SECURITY` · **Regla o requisito**: `REQ-01.13`
- **Ubicación**: `src/alta_personas/main.py` (líneas `1-7`)
- **Evidencia**: La cláusula contractual REQ-01.13 y design.md §2 exigen iniciar el servidor ASGI con access log y telemetría externa deshabilitados, documentado en docs/uvicorn-command.md y verificado mediante una prueba operacional. El archivo docs/uvicorn-command.md no existe en el repositorio, src/alta_personas/main.py solo expone app = crear_app(...) sin definir el comando de arranque seguro, y no existe ningún test en la suite que verifique operacionalmente esta condición.
- **Remediación**: Crear docs/uvicorn-command.md especificando el comando de arranque ASGI con --no-access-log e implementar un test operacional vinculado a REQ-01.13 que compruebe la desactivación de logs de acceso y telemetría externa.

### [HIGH] `AGY-SEC-002` — Ausencia de límite de tamaño en el stream crudo y violación de precedencia ante cuerpos grandes
- **Dimensión**: `SECURITY` · **Regla o requisito**: `security-policies.md#sec-input-validation`
- **Ubicación**: `src/alta_personas/shared/web/correlation.py` (líneas `32-61`)
- **Evidencia**: MiddlewareCorrelacion solo evalúa request.headers.get('content-length'). Cuando una petición no envía Content-Length, envía un valor falsificado o usa chunked transfer, el middleware no mide el stream y cede el control a call_next(request). En router.py:134-150, se evalúan Content-Type y query parameters antes de verificar el cuerpo, respondiendo 422 en lugar de 413 según la regla de precedencia de security-policies.md §3.3. Además, router.py:150 lee el cuerpo completo con await request.body() antes de comprobar su longitud, permitiendo consumir memoria arbitraria (denegación de servicio).
- **Remediación**: Medir los bytes crudos directamente en MiddlewareCorrelacion antes de enrutar o delegar la petición, consumiendo a lo sumo 8.193 bytes y retornando 413 CUERPO_DEMASIADO_GRANDE de forma temprana e independiente de los headers recibidos.

### [HIGH] `AGY-SEC-003` — Test test_handler_500_registra_error no verifica la respuesta 500 ni el registro seguro de errores
- **Dimensión**: `SECURITY` · **Regla o requisito**: `security-policies.md#sec-secure-error-handling`
- **Ubicación**: `tests/integration/test_cr_findings.py` (líneas `533-571`)
- **Evidencia**: En tests/integration/test_cr_findings.py:533-571, test_handler_500_registra_error está marcado con REQ-01.11 para validar el manejo de fallas inesperadas y su respuesta 500 sin exponer detalles sensibles. Sin embargo, el test envía un payload válido y ejecuta assert response.status_code == 201 en la línea 569, sin provocar ningún fallo interno ni verificar la respuesta 500 ni el formato ProblemDetails seguro.
- **Remediación**: Modificar el test para inducir una excepción interna en el servicio o repositorio y verificar que el endpoint responda 500 con ProblemDetails seguro (código ERROR_INTERNO, correlation_id) y sin volcar trazas ni PII en los logs.

### [HIGH] `AGY-SEC-004` — Test test_integrity_error_ajeno_a_documento_es_500 omite la prueba de error 500
- **Dimensión**: `SECURITY` · **Regla o requisito**: `security-policies.md#sec-secure-error-handling`
- **Ubicación**: `tests/integration/test_cr_findings.py` (líneas `574-599`)
- **Evidencia**: En tests/integration/test_cr_findings.py:574-599, test_integrity_error_ajeno_a_documento_es_500 está marcado con REQ-01.11 para comprobar que un IntegrityError ajeno a uq_personas_documento resulta en 500 ERROR_INTERNO. El test realiza una primera inserción con assert response1.status_code == 201 y finaliza sin simular el IntegrityError ajeno ni realizar ninguna aserción sobre el status 500.
- **Remediación**: Implementar la simulación de un IntegrityError por colisión de clave primaria u otra causa ajena a uq_personas_documento y verificar la respuesta 500 ERROR_INTERNO.

### [HIGH] `AGY-SEC-005` — Test de exceso de tamaño de cuerpo acepta códigos 422 y 500
- **Dimensión**: `SECURITY` · **Regla o requisito**: `security-policies.md#sec-input-validation`
- **Ubicación**: `tests/integration/test_persona_alta_api.py` (líneas `549-570`)
- **Evidencia**: En tests/integration/test_persona_alta_api.py:549-570, test_cuerpo_mayor_8192_bytes_responde_413_o_500 verifica el límite de tamaño de cuerpo pero contiene la aserción assert response.status_code in [413, 422, 500] (línea 569). La política de validación y precedencia exige que un cuerpo que exceda 8.192 bytes responda estrictamente 413 CUERPO_DEMASIADO_GRANDE.
- **Remediación**: Cambiar la aserción a assert response.status_code == 413 y comprobar que el cuerpo de la respuesta contenga code == 'CUERPO_DEMASIADO_GRANDE'.

### [HIGH] `AGY-SEC-006` — Test test_cuerpo_sin_content_length_mayor_8192_responde_413 envía Content-Length automáticamente
- **Dimensión**: `SECURITY` · **Regla o requisito**: `security-policies.md#sec-input-validation`
- **Ubicación**: `tests/integration/test_cr_findings.py` (líneas `78-106`)
- **Evidencia**: En tests/integration/test_cr_findings.py:78-106, el test afirma verificar el rechazo 413 cuando una petición no incluye Content-Length, pero utiliza client.post(..., json=payload). El parámetro json de TestClient calcula y adjunta automáticamente el encabezado Content-Length, por lo que el test no evalúa el comportamiento ante la ausencia del encabezado.
- **Remediación**: Invocar client.post con content=... en bytes crudos y sin encabezado Content-Length para verificar la medición real del cuerpo en el servidor.
