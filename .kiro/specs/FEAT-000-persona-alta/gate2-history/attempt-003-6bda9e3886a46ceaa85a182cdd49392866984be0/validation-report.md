# Reporte del Gate 2 — `FEAT-000`

- **Veredicto**: **❌ REJECTED**
- **Modo**: `full` · **Versión de spec**: `1.9.0`
- **Commit evaluado**: `6bda9e3886a46ceaa85a182cdd49392866984be0`
- **Gatekeeper**: `0.4.1` sobre `google-antigravity-sdk`
- **Fecha**: `2026-12-13T20:29:55+00:00`

## 1. Pre-flight determinista
| Check | Estado | Exit | Duración (s) |
| :--- | :---: | :---: | ---: |
| Linter (ruff) | `PASS` | 0 | 0.1 |
| Formato (ruff format) | `PASS` | 0 | 0.0 |
| Tipos (mypy) | `PASS` | 0 | 5.0 |
| Fronteras de arquitectura | `PASS` | None | 0.0 |
| Tests unitarios, de integración y PBT con cobertura | `PASS` | 0 | 55.9 |
| SAST (bandit) | `PASS` | 0 | 0.5 |
| Dependencias vulnerables (pip-audit) | `PASS` | 0 | 2.9 |

## 2. Resumen
| Métrica | Valor |
| :--- | :---: |
| Cláusulas EARS verificadas | 13 / 13 |
| Propiedades PBT verificadas | 3 / 5 |
| Hallazgos CRITICAL / HIGH | 0 / 8 |
| Hallazgos MEDIUM / LOW | 0 / 0 |
| Auditores con error | 0 |

## 3. Trazabilidad de requisitos
| Requisito | Estado | Implementación | Tests | Brecha |
| :---: | :---: | :--- | :--- | :--- |
| `REQ-01.1` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:47-67`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:23-45`, `src/alta_personas/modules/personas/presentation/router.py:198-216` | `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_alta_valida_ida_y_vuelta`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_persona_responde_201`, `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_crea_persona`, `tests/integration/test_cr_findings.py::TestCR13UnitPostconditions::test_alta_confirma_y_verifica_fila` | — |
| `REQ-01.2` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:49-77`, `src/alta_personas/modules/personas/presentation/router.py:212-216` | `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_alta_valida_ida_y_vuelta`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_persona_responde_201` | — |
| `REQ-01.3` | `VERIFIED` | `src/alta_personas/modules/personas/domain/persona.py:57-63`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:45-56`, `src/alta_personas/shared/web/problem.py:54-63` | `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_secuencia_conserva_primera_alta`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_duplicado_responde_409`, `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_documento_duplicado_lanza_error` | — |
| `REQ-01.4` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:60-67`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:62-64` | `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_secuencia_conserva_primera_alta`, `tests/integration/test_cr_findings.py::TestCR13UnitPostconditions::test_duplicado_conserva_primera_fila` | — |
| `REQ-01.5` | `VERIFIED` | `src/alta_personas/modules/personas/presentation/schemas.py:19-95`, `src/alta_personas/modules/personas/presentation/router.py:33-95`, `src/alta_personas/modules/personas/presentation/router.py:98-123`, `src/alta_personas/modules/personas/domain/persona.py:48-55`, `src/alta_personas/modules/personas/domain/persona.py:66-84`, `src/alta_personas/shared/web/correlation.py:35-45` | `tests/properties/test_persona_alta_pbt.py::TestProp03MayoriaEdad::test_umbral_de_mayoria_de_edad`, `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_familias_invalidas_no_mutan_ni_reflejan`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_entrada_invalida_responde_422`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_menor_de_edad_responde_422`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_content_type_invalido_responde_422` | — |
| `REQ-01.6` | `VERIFIED` | `src/alta_personas/modules/personas/presentation/router.py:133-196`, `src/alta_personas/modules/personas/application/alta_persona.py:44-46` | `tests/properties/test_persona_alta_pbt.py::TestProp03MayoriaEdad::test_umbral_de_mayoria_de_edad`, `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_familias_invalidas_no_mutan_ni_reflejan` | — |
| `REQ-01.7` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:28-48`, `src/alta_personas/modules/personas/presentation/router.py:164-183` | `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_familias_invalidas_no_mutan_ni_reflejan` | — |
| `REQ-01.8` | `VERIFIED` | `src/alta_personas/shared/web/correlation.py:93-105`, `src/alta_personas/shared/web/problem.py:90-97`, `src/alta_personas/modules/personas/domain/persona.py:43-45`, `src/alta_personas/shared/db.py:50-55` | `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores`, `tests/integration/test_persona_alta_api.py::TestLogsSinDatos::test_log_no_contiene_datos_personales`, `tests/unit/test_persona_dominio.py::TestPersona::test_repr_no_contiene_datos_personales` | — |
| `REQ-01.9` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:28-48`, `src/alta_personas/shared/web/problem.py:54-104` | `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_datos_no_aparecen_en_error_409`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_falla_inesperada_revierte_y_responde_500_seguro` | — |
| `REQ-01.10` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:47-47`, `src/alta_personas/shared/web/correlation.py:53-56` | `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_404_no_refleja_query_ni_headers`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_405_no_refleja_datos` | — |
| `REQ-01.11` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:87-104` | `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_falla_inesperada_revierte_y_responde_500_seguro`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_integrity_error_de_clave_primaria_responde_500_y_no_agrega_fila` | — |
| `REQ-01.12` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:60-67`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:62-64` | `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_falla_inesperada_revierte_y_responde_500_seguro`, `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_error_no_persiste` | — |
| `REQ-01.13` | `VERIFIED` | `docs/uvicorn-command.md:1-6`, `src/alta_personas/app.py:63-73`, `src/alta_personas/main.py:1-7` | `tests/integration/test_asgi_operational.py::test_comando_uvicorn_sirve_sin_logs_de_acceso_ni_telemetria_externa` | — |

## 4. Propiedades de correctitud
| Propiedad | Estado | Tests | Notas |
| :---: | :---: | :--- | :--- |
| `PROP-01` | `VERIFIED` | `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_alta_valida_ida_y_vuelta`, `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_limite_bisiesto_no_incluye_adulto_del_dia_siguiente` | — |
| `PROP-02` | `WEAK` | `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_secuencia_conserva_primera_alta` | La estrategia fija fecha_nacimiento al valor constante date(1900, 1, 1) en lugar de generarla según el dominio declarado en design.md ('misma estrategia que PROP-01'), y la generación de documentos no garantiza pares con el mismo número y distinto tipo en el pool aleatorio. |
| `PROP-03` | `VERIFIED` | `tests/properties/test_persona_alta_pbt.py::TestProp03MayoriaEdad::test_umbral_de_mayoria_de_edad` | — |
| `PROP-04` | `WEAK` | `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_familias_invalidas_no_mutan_ni_reflejan` | Las estrategias de mutación cubren un rango artificialmente estrecho respecto a design.md §4: número de DNI inválido restringido solo a 'x', número de pasaporte inválido restringido solo a '-', tipo_documento inválido restringido a minúsculas, texto largo restringido a repeticiones de 'a', y email inválido restringido a 'sin-arroba' o 'a'*N. |
| `PROP-05` | `VERIFIED` | `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores` | — |

## 5. Hallazgos
### [HIGH] `GK-REFS-001` — Referencias de los auditores que no existen en el clean-room
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `referencias`
- **Ubicación**: `gatekeeper`
- **Evidencia**: 2 con referencias inexistentes. REQ-01.5: 'src/alta_personas/modules/personas/presentation/schemas.py:19-95': fuera de rango (src/alta_personas/modules/personas/presentation/schemas.py tiene 94 líneas); 'src/alta_personas/modules/personas/domain/persona.py:66-84': fuera de rango (src/alta_personas/modules/personas/domain/persona.py tiene 83 líneas); REQ-01.13: 'docs/uvicorn-command.md:1-6': fuera de rango (docs/uvicorn-command.md tiene 5 líneas); 'src/alta_personas/main.py:1-7': fuera de rango (src/alta_personas/main.py tiene 6 líneas)
- **Remediación**: Un veredicto sin evidencia verificable no es confiable: volver a ejecutar los auditores. Si el auditor cita archivos que existen, revisar que el clean-room los incluya.

### [HIGH] `GK-PROP-001` — Propiedad PROP-02 en estado WEAK
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `PROP-02`
- **Ubicación**: `spec`
- **Evidencia**: La estrategia fija fecha_nacimiento al valor constante date(1900, 1, 1) en lugar de generarla según el dominio declarado en design.md ('misma estrategia que PROP-01'), y la generación de documentos no garantiza pares con el mismo número y distinto tipo en el pool aleatorio.
- **Remediación**: Escribir o reforzar el test de propiedad con generadores del dominio declarado.

### [HIGH] `GK-PROP-002` — Propiedad PROP-04 en estado WEAK
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `PROP-04`
- **Ubicación**: `spec`
- **Evidencia**: Las estrategias de mutación cubren un rango artificialmente estrecho respecto a design.md §4: número de DNI inválido restringido solo a 'x', número de pasaporte inválido restringido solo a '-', tipo_documento inválido restringido a minúsculas, texto largo restringido a repeticiones de 'a', y email inválido restringido a 'sin-arroba' o 'a'*N.
- **Remediación**: Escribir o reforzar el test de propiedad con generadores del dominio declarado.

### [HIGH] `AGY-QUAL-001` — Estrategia de mutaciones de PROP-04 artificialmente estrecha
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `PROP-04`
- **Ubicación**: `tests/properties/test_persona_alta_pbt.py` (líneas `347-372`)
- **Evidencia**: En _mutaciones_invalidas(), los generadores de casos inválidos usan alfabetos triviales de un solo caracter ('x' para DNI inválido, '-' para pasaporte inválido, 'a' para texto largo y email) y conjuntos fijos en lugar de las estrategias declaradas en design.md §4 (st.text hasta 1000 code points filtrado por no cumplir el formato, texto Unicode arbitrario fuera de catálogo, etc.), reduciendo artificialmente el espacio de búsqueda.
- **Remediación**: Actualizar las estrategias en tests/properties/test_persona_alta_pbt.py para que cubran el dominio completo declarado en design.md §4 usando st.text con filtrado de expresiones regulares y caracteres varios.

### [HIGH] `AGY-QUAL-002` — Hardcoding de fecha_nacimiento en test de propiedad PROP-02
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `PROP-02`
- **Ubicación**: `tests/properties/test_persona_alta_pbt.py` (líneas `268-285`)
- **Evidencia**: En test_secuencia_conserva_primera_alta (línea 277), se fija 'nacimiento = date(1900, 1, 1)' para todas las personas de la secuencia generada en lugar de utilizar la estrategia de generación declarada en design.md ('misma estrategia que PROP-01', cubriendo fechas entre 1900 y Hoy - 18 años).
- **Remediación**: Modificar test_secuencia_conserva_primera_alta en tests/properties/test_persona_alta_pbt.py para generar nacimientos válidos en el rango declarado en design.md para cada persona de la secuencia.

### [HIGH] `AGY-QUAL-003` — Aserción superficial de id en test_alta_persona_crea_persona
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `REQ-01.2`
- **Ubicación**: `tests/unit/test_alta_persona_servicio.py` (líneas `81-90`)
- **Evidencia**: En test_alta_persona_crea_persona (línea 83), el test asociado a REQ-01.2 afirma 'assert resultado.id is not None'. Esto constituye una aserción superficial que no valida que el identificador devuelto sea un UUID v4 canónico como exige la cláusula REQ-01.2 y design.md.
- **Remediación**: Reemplazar 'assert resultado.id is not None' por la validación canónica de UUID v4: verificar que UUID(resultado.id).version == 4 y str(UUID(resultado.id)) == resultado.id.

### [HIGH] `AGY-QUAL-004` — Captura genérica de Exception en validación de presentación
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `REQ-01.5`
- **Ubicación**: `src/alta_personas/modules/personas/presentation/router.py` (líneas `174-196`)
- **Evidencia**: En el router de presentación (líneas 176 y 189), se capturan excepciones genéricas con 'except Exception:' durante la validación Pydantic (model_validate) y la conversión de fecha (date.fromisoformat), respondiendo 422 ENTRADA_INVALIDA. Esto suprime errores de programación inesperados o excepciones del sistema que deberían propagarse como 500 ERROR_INTERNO.
- **Remediación**: En src/alta_personas/modules/personas/presentation/router.py, reemplazar 'except Exception:' por 'except pydantic.ValidationError:' en la validación del modelo y 'except ValueError:' en date.fromisoformat.

### [HIGH] `AGY-QUAL-005` — Tests en tests/unit/ con dependencias externas que rompen la ejecución de la suite
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `tech.md`
- **Ubicación**: `tests/unit/test_validar_informe_revision.py` (líneas `10-12`)
- **Evidencia**: En tests/unit/ existen 9 archivos de test (test_archive_workflow_artifacts.py, test_gen_feature_map.py, test_new_feature.py, test_registrar_gate2.py, test_showcase.py, test_validar_handoff_gate2.py, test_validar_informe_revision.py, test_validar_workflow.py, test_xs_audit_scope.py) que importan 'scripts.sfgf'. Dado que scripts/ no está en el proyecto ni en el clean-room, la ejecución del comando estándar de tech.md §2 ('uv run pytest tests/unit -q') o 'uv run pytest' falla durante la recolección con ModuleNotFoundError.
- **Remediación**: Mover o excluir los tests de scripts/workflow fuera de tests/unit/ para preservar tests/unit/ exclusivamente para pruebas unitarias de la aplicación que ejecuten de forma limpia.
