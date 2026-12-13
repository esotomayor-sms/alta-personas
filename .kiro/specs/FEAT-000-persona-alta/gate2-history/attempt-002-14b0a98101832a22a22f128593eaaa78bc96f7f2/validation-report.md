# Reporte del Gate 2 — `FEAT-000`

- **Veredicto**: **❌ REJECTED**
- **Modo**: `full` · **Versión de spec**: `1.9.0`
- **Commit evaluado**: `14b0a98101832a22a22f128593eaaa78bc96f7f2`
- **Gatekeeper**: `0.4.0` sobre `google-antigravity-sdk`
- **Fecha**: `2026-12-13T04:01:45+00:00`

## 1. Pre-flight determinista
| Check | Estado | Exit | Duración (s) |
| :--- | :---: | :---: | ---: |
| Linter (ruff) | `PASS` | 0 | 0.1 |
| Formato (ruff format) | `PASS` | 0 | 0.0 |
| Tipos (mypy) | `PASS` | 0 | 3.6 |
| Fronteras de arquitectura | `PASS` | None | 0.0 |
| Tests unitarios, de integración y PBT con cobertura | `PASS` | 0 | 44.4 |
| SAST (bandit) | `PASS` | 0 | 0.5 |
| Dependencias vulnerables (pip-audit) | `PASS` | 0 | 2.6 |

## 2. Resumen
| Métrica | Valor |
| :--- | :---: |
| Cláusulas EARS verificadas | 12 / 13 |
| Propiedades PBT verificadas | 3 / 5 |
| Hallazgos CRITICAL / HIGH | 3 / 6 |
| Hallazgos MEDIUM / LOW | 1 / 2 |
| Auditores con error | 0 |

## 3. Trazabilidad de requisitos
| Requisito | Estado | Implementación | Tests | Brecha |
| :---: | :---: | :--- | :--- | :--- |
| `REQ-01.1` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:28-78`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:23-57`, `src/alta_personas/modules/personas/presentation/router.py:125-217` | `tests/properties/test_persona_alta_pbt.py::test_alta_valida_ida_y_vuelta`, `tests/integration/test_persona_alta_api.py::test_alta_persona_responde_201`, `tests/unit/test_alta_persona_servicio.py::test_alta_persona_crea_persona` | — |
| `REQ-01.2` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:48-77`, `src/alta_personas/modules/personas/presentation/router.py:212-216` | `tests/properties/test_persona_alta_pbt.py::test_alta_valida_ida_y_vuelta`, `tests/integration/test_persona_alta_api.py::test_alta_persona_responde_201` | — |
| `REQ-01.3` | `VERIFIED` | `src/alta_personas/modules/personas/domain/persona.py:57-64`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:45-56`, `src/alta_personas/modules/personas/infrastructure/tabla_personas.py:9-20` | `tests/properties/test_persona_alta_pbt.py::test_secuencia_conserva_primera_alta`, `tests/integration/test_persona_alta_api.py::test_alta_duplicado_responde_409`, `tests/unit/test_alta_persona_servicio.py::test_alta_persona_documento_duplicado_lanza_error` | — |
| `REQ-01.4` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:61-66`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:62-64` | `tests/properties/test_persona_alta_pbt.py::test_secuencia_conserva_primera_alta`, `tests/integration/test_cr_findings.py::test_duplicado_conserva_primera_fila` | — |
| `REQ-01.5` | `VERIFIED` | `src/alta_personas/modules/personas/presentation/router.py:33-95`, `src/alta_personas/modules/personas/presentation/router.py:133-196`, `src/alta_personas/modules/personas/presentation/schemas.py:19-95`, `src/alta_personas/modules/personas/domain/persona.py:48-55`, `src/alta_personas/modules/personas/domain/persona.py:66-84` | `tests/properties/test_persona_alta_pbt.py::test_umbral_de_mayoria_de_edad`, `tests/properties/test_persona_alta_pbt.py::test_familias_invalidas_no_mutan_ni_reflejan`, `tests/integration/test_persona_alta_api.py::test_entrada_invalida_responde_422`, `tests/integration/test_persona_alta_api.py::test_menor_de_edad_responde_422`, `tests/integration/test_persona_alta_api.py::test_content_type_invalido_responde_422`, `tests/integration/test_persona_alta_api.py::test_content_type_ausente_responde_422` | — |
| `REQ-01.6` | `VERIFIED` | `src/alta_personas/modules/personas/presentation/router.py:133-196`, `src/alta_personas/modules/personas/application/alta_persona.py:45` | `tests/properties/test_persona_alta_pbt.py::test_umbral_de_mayoria_de_edad`, `tests/properties/test_persona_alta_pbt.py::test_familias_invalidas_no_mutan_ni_reflejan` | — |
| `REQ-01.7` | `VERIFIED` | `src/alta_personas/modules/personas/presentation/router.py:39-45`, `src/alta_personas/modules/personas/presentation/router.py:165-171`, `src/alta_personas/modules/personas/presentation/router.py:177-183`, `src/alta_personas/shared/web/problem.py:28-49` | `tests/properties/test_persona_alta_pbt.py::test_familias_invalidas_no_mutan_ni_reflejan` | — |
| `REQ-01.8` | `VERIFIED` | `src/alta_personas/shared/web/correlation.py:93-105`, `src/alta_personas/shared/web/problem.py:88-97`, `src/alta_personas/modules/personas/domain/persona.py:43-45`, `src/alta_personas/shared/db.py:50-55` | `tests/properties/test_persona_alta_pbt.py::test_datos_personales_fuera_de_logs_y_errores`, `tests/integration/test_persona_alta_api.py::test_log_no_contiene_datos_personales`, `tests/unit/test_persona_dominio.py::test_repr_no_contiene_datos_personales`, `tests/integration/test_cr_findings.py::test_log_contiene_campos_extra_correctos` | — |
| `REQ-01.9` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:28-49`, `src/alta_personas/shared/web/problem.py:54-104`, `src/alta_personas/shared/web/correlation.py:84-91` | `tests/properties/test_persona_alta_pbt.py::test_datos_personales_fuera_de_logs_y_errores`, `tests/integration/test_persona_alta_api.py::test_datos_no_aparecen_en_error_409` | — |
| `REQ-01.10` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:47`, `src/alta_personas/shared/web/correlation.py:49-57` | `tests/properties/test_persona_alta_pbt.py::test_datos_personales_fuera_de_logs_y_errores`, `tests/integration/test_cr_findings.py::test_404_no_refleja_query_ni_headers`, `tests/integration/test_cr_findings.py::test_405_no_refleja_datos` | — |
| `REQ-01.11` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:87-104`, `src/alta_personas/modules/personas/application/alta_persona.py:61-66` | `tests/integration/test_cr_findings.py::test_falla_inesperada_revierte_y_responde_500_seguro`, `tests/integration/test_cr_findings.py::test_integrity_error_de_clave_primaria_responde_500_y_no_agrega_fila` | — |
| `REQ-01.12` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:61-66`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:62-64` | `tests/unit/test_alta_persona_servicio.py::test_alta_persona_error_revierte`, `tests/unit/test_alta_persona_servicio.py::test_alta_persona_error_no_persiste`, `tests/integration/test_cr_findings.py::test_falla_inesperada_revierte_y_responde_500_seguro`, `tests/integration/test_cr_findings.py::test_integrity_error_de_clave_primaria_responde_500_y_no_agrega_fila` | — |
| `REQ-01.13` | `PARTIAL` | `src/alta_personas/app.py:65-73` | `tests/integration/test_asgi_operational.py::test_comando_uvicorn_sirve_sin_logs_de_acceso_ni_telemetria_externa` | El archivo comprometido en design.md §2 (línea 38) 'docs/uvicorn-command.md' no existe en el clean-room. Como consecuencia, el test operacional tests/integration/test_asgi_operational.py::test_comando_uvicorn_sirve_sin_logs_de_acceso_ni_telemetria_externa falla con FileNotFoundError y no es posible verificar la configuración de despliegue ASGI con access log deshabilitado y sin telemetría externa exigida por REQ-01.13. |

## 4. Propiedades de correctitud
| Propiedad | Estado | Tests | Notas |
| :---: | :---: | :--- | :--- |
| `PROP-01` | `VERIFIED` | `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_alta_valida_ida_y_vuelta`, `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_limite_bisiesto_no_incluye_adulto_del_dia_siguiente` | — |
| `PROP-02` | `VERIFIED` | `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_secuencia_conserva_primera_alta` | — |
| `PROP-03` | `WEAK` | `tests/properties/test_persona_alta_pbt.py::TestProp03MayoriaEdad::test_umbral_de_mayoria_de_edad` | La estrategia @given omite el muestreo en la ventana de +/-3 días respecto al umbral de mayoría de edad exigido por design.md §4, reduciendo la probabilidad de evaluar dinámicamente la frontera a un nivel estadísticamente despreciable. |
| `PROP-04` | `WEAK` | `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_familias_invalidas_no_mutan_ni_reflejan` | Las mutaciones invalidas usan alfabetos triviales fijos y _solicitud_invalida no inserta el marcador M en el valor del campo inválido sino en campos válidos, por lo que la aserción de no-reflexión no verifica el valor inválido. |
| `PROP-05` | `VERIFIED` | `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores` | — |

## 5. Hallazgos
### [HIGH] `GK-REFS-001` — Referencias de los auditores que no existen en el clean-room
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `referencias`
- **Ubicación**: `gatekeeper`
- **Evidencia**: 12 con referencias inexistentes. REQ-01.1: 'src/alta_personas/modules/personas/application/alta_persona.py:28-78': fuera de rango (src/alta_personas/modules/personas/application/alta_persona.py tiene 77 líneas); 'tests/properties/test_persona_alta_pbt.py::test_alta_valida_ida_y_vuelta': tests/properties/test_persona_alta_pbt.py no define test_alta_valida_ida_y_vuelta; 'tests/integration/test_persona_alta_api.py::test_alta_persona_responde_201': tests/integration/test_persona_alta_api.py no define test_alta_persona_responde_201; 'tests/unit/test_alta_persona_servicio.py::test_alta_persona_crea_persona': tests/unit/test_alta_persona_servicio.py no define test_alta_persona_crea_persona; REQ-01.2: 'tests/properties/test_persona_alta_pbt.py::test_alta_valida_ida_y_vuelta': tests/properties/test_persona_alta_pbt.py no define test_alta_valida_ida_y_vuelta; 'tests/integration/test_persona_alta_api.py::test_alta_persona_responde_201': tests/integration/test_persona_alta_api.py no define test_alta_persona_responde_201; REQ-01.3: 'tests/properties/test_persona_alta_pbt.py::test_secuencia_conserva_primera_alta': tests/properties/test_persona_alta_pbt.py no define test_secuencia_conserva_primera_alta; 'tests/integration/test_persona_alta_api.py::test_alta_duplicado_responde_409': tests/integration/test_persona_alta_api.py no define test_alta_duplicado_responde_409; 'tests/unit/test_alta_per
- **Remediación**: Un veredicto sin evidencia verificable no es confiable: volver a ejecutar los auditores. Si el auditor cita archivos que existen, revisar que el clean-room los incluya.

### [CRITICAL] `GK-TRACE-001` — Cláusula REQ-01.13 en estado PARTIAL
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `REQ-01.13`
- **Ubicación**: `spec`
- **Evidencia**: El archivo comprometido en design.md §2 (línea 38) 'docs/uvicorn-command.md' no existe en el clean-room. Como consecuencia, el test operacional tests/integration/test_asgi_operational.py::test_comando_uvicorn_sirve_sin_logs_de_acceso_ni_telemetria_externa falla con FileNotFoundError y no es posible verificar la configuración de despliegue ASGI con access log deshabilitado y sin telemetría externa exigida por REQ-01.13.
- **Remediación**: Implementar la cláusula y agregar un test que falle si se rompe.

### [HIGH] `GK-PROP-001` — Propiedad PROP-03 en estado WEAK
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `PROP-03`
- **Ubicación**: `spec`
- **Evidencia**: La estrategia @given omite el muestreo en la ventana de +/-3 días respecto al umbral de mayoría de edad exigido por design.md §4, reduciendo la probabilidad de evaluar dinámicamente la frontera a un nivel estadísticamente despreciable.
- **Remediación**: Escribir o reforzar el test de propiedad con generadores del dominio declarado.

### [HIGH] `GK-PROP-002` — Propiedad PROP-04 en estado WEAK
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `PROP-04`
- **Ubicación**: `spec`
- **Evidencia**: Las mutaciones invalidas usan alfabetos triviales fijos y _solicitud_invalida no inserta el marcador M en el valor del campo inválido sino en campos válidos, por lo que la aserción de no-reflexión no verifica el valor inválido.
- **Remediación**: Escribir o reforzar el test de propiedad con generadores del dominio declarado.

### [CRITICAL] `AGY-FUNC-001` — Archivo de configuración de despliegue docs/uvicorn-command.md ausente en clean-room
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `REQ-01.13`
- **Ubicación**: `docs/uvicorn-command.md`
- **Evidencia**: El archivo docs/uvicorn-command.md comprometido en design.md línea 38 para la configuración y documentación de despliegue de Uvicorn no existe en el workspace. Debido a esto, la prueba operacional tests/integration/test_asgi_operational.py::test_comando_uvicorn_sirve_sin_logs_de_acceso_ni_telemetria_externa falla en la línea 21 con FileNotFoundError: [Errno 2] No such file or directory: '/tmp/.../docs/uvicorn-command.md', incumpliendo la verificación operacional exigida por la cláusula EARS REQ-01.13.
- **Remediación**: Crear el archivo docs/uvicorn-command.md documentando el comando de arranque 'uvicorn alta_personas.main:app --no-access-log' y especificando la exclusión de telemetría externa según lo estipulado en design.md y REQ-01.13.

### [LOW] `AGY-FUNC-002` — Tests de herramientas de plataforma SF-GF presentes en tests/unit/ causan fallos de colección
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `cleanroom`
- **Ubicación**: `tests/unit/test_xs_audit_scope.py` (líneas `1-18`)
- **Evidencia**: Se encuentran 9 archivos de test en tests/unit/ (test_archive_workflow_artifacts.py, test_gen_feature_map.py, test_new_feature.py, test_registrar_gate2.py, test_showcase.py, test_validar_handoff_gate2.py, test_validar_informe_revision.py, test_validar_workflow.py, test_xs_audit_scope.py) que corresponden a scripts de tooling de la plataforma SF-GF (scripts.sfgf). Al no existir la carpeta scripts/ en el clean-room, la ejecución global 'uv run pytest' se interrumpe durante la colección con ModuleNotFoundError: No module named 'scripts'.
- **Remediación**: Eliminar o reubicar fuera de tests/unit/ los 9 archivos de test pertenecientes al tooling de SF-GF, o configurar testpaths en pyproject.toml para acotar la ejecución a las pruebas de la Feature.

### [HIGH] `AGY-QUAL-001` — PROP-04 no inyecta el marcador de no-reflexión en los valores de campos inválidos
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `REQ-01.7`
- **Ubicación**: `tests/properties/test_persona_alta_pbt.py` (líneas `436-471`)
- **Evidencia**: En design.md §4 (PROP-04) se exige que la entrada inválida 'contiene un marcador M (en el valor de un campo inválido, como cada una de las seis claves permitidas o como clave extra o como nombre o valor de un parámetro de query)' para comprobar que no se refleje. En _solicitud_invalida (líneas 436-471), cuando la mutación es tipo_documento, numero_documento, fecha o email, el valor mutado se asigna directamente desde _mutaciones_invalidas (e.g. 'dni', 'x', 'sin-arroba') sin contener el marcador M; el marcador solo se preserva en los campos válidos nombre y apellido. Consecuentemente, assert marcador not in response.text en _assert_problem no verifica la ausencia de reflexión del valor del campo inválido en la respuesta 422.
- **Remediación**: Modificar _solicitud_invalida en tests/properties/test_persona_alta_pbt.py para que en las familias de campos inválidos el valor asignado incorpore el marcador M (o se verifique explícitamente la ausencia del valor inválido en response.text).

### [HIGH] `AGY-QUAL-002` — Estrategia de generación de PROP-03 omite la distribución de frontera de +/-3 días
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `PROP-03`
- **Ubicación**: `tests/properties/test_persona_alta_pbt.py` (líneas `297-301`)
- **Evidencia**: design.md §4 define para PROP-03 la estrategia: 'fecha_nacimiento: st.one_of de fechas uniformes en [1900-01-01, 9999-12-31] (...) y de fechas a +/-3 días del umbral de Hoy'. En test_umbral_de_mayoria_de_edad (línea 299), la estrategia únicamente genera fechas uniformes con st.dates(min_value=date(1900, 1, 1), max_value=date(9999, 12, 31)). Al muestrear uniformemente sobre 8.000 años, la probabilidad de que una fecha caiga cerca de la frontera de 18 años es ~0.0002%, omitiendo la verificación aleatoria de la invariante en el umbral crítico y limitándola a los ejemplos estáticos.
- **Remediación**: Actualizar la estrategia @given de test_umbral_de_mayoria_de_edad en tests/properties/test_persona_alta_pbt.py para combinar mediante st.data() o estrategia compuesta st.one_of entre fechas uniformes [1900-01-01, 9999-12-31] y fechas a +/-3 días del umbral de mayoría de edad de hoy.

### [MEDIUM] `AGY-QUAL-003` — test_alta_persona_error_revierte no verifica la invocación a revertir
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `REQ-01.4`
- **Ubicación**: `tests/unit/test_alta_persona_servicio.py` (líneas `154-169`)
- **Evidencia**: En tests/unit/test_alta_persona_servicio.py líneas 154-169, test_alta_persona_error_revierte documenta 'AltaPersona llama a revertir si hay error en confirmar', pero tras ejecutar con patch.object(repositorio, 'confirmar', side_effect=RuntimeError('Error')) solo comprueba with pytest.raises(RuntimeError). No incluye ninguna aserción sobre repositorio.revertir ni verifica que el rollback haya ocurrido.
- **Remediación**: Agregar en test_alta_persona_error_revierte un spy o mock sobre repositorio.revertir y asertar assert repositorio.revertir.call_count == 1 tras la captura de la excepción.

### [HIGH] `AGY-QUAL-004` — Prueba operacional falla por ausencia de docs/uvicorn-command.md
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `REQ-01.13`
- **Ubicación**: `tests/integration/test_asgi_operational.py` (líneas `20-24`)
- **Evidencia**: design.md §2 y REQ-01.13 estipulan el archivo docs/uvicorn-command.md como artefacto versionado del comando Uvicorn con --no-access-log sin telemetría externa. En tests/integration/test_asgi_operational.py líneas 20-24, la prueba operacional intenta leer (root / 'docs' / 'uvicorn-command.md'), fallando con FileNotFoundError debido a que dicho archivo no existe en el repositorio.
- **Remediación**: Crear el archivo docs/uvicorn-command.md conteniendo la documentación del comando 'uvicorn alta_personas.main:app --no-access-log' y la declaración de ausencia de telemetría externa requerida por la prueba.

### [LOW] `AGY-QUAL-005` — Artefactos de test del workflow SF-GF residuales en tests/unit/
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `cleanroom`
- **Ubicación**: `tests/unit/test_archive_workflow_artifacts.py` (líneas `10-12`)
- **Evidencia**: Se identificaron 9 archivos de test en tests/unit/ ajenos al módulo de la feature: test_archive_workflow_artifacts.py, test_gen_feature_map.py, test_new_feature.py, test_registrar_gate2.py, test_showcase.py, test_validar_handoff_gate2.py, test_validar_informe_revision.py, test_validar_workflow.py y test_xs_audit_scope.py. Todos importan scripts.sfgf (inexistente en clean-room), impidiendo la ejecución limpia de pytest sin filtros.
- **Remediación**: Eliminar de tests/unit/ los tests residuales correspondientes a scripts.sfgf para permitir la recolección global de la suite de la feature sin errores.

### [CRITICAL] `AGY-SEC-001` — Falta archivo docs/uvicorn-command.md para verificación operacional de REQ-01.13
- **Dimensión**: `SECURITY` · **Regla o requisito**: `security-policies.md#sec-framework-telemetry`
- **Ubicación**: `tests/integration/test_asgi_operational.py` (líneas `18-24`)
- **Evidencia**: El test operacional test_comando_uvicorn_sirve_sin_logs_de_acceso_ni_telemetria_externa falla con FileNotFoundError en tests/integration/test_asgi_operational.py:21. El archivo docs/uvicorn-command.md comprometido en design.md §2 y requerido por REQ-01.13 para operar Uvicorn con --no-access-log y sin telemetría externa no existe en el clean-room.
- **Remediación**: Crear el archivo docs/uvicorn-command.md documentando el comando 'uvicorn alta_personas.main:app --no-access-log' y declarando que la telemetría externa está deshabilitada, satisfaciendo REQ-01.13 y permitiendo la ejecución exitosa de la prueba operacional.
