# Reporte del Gate 2 — `FEAT-000`

- **Veredicto**: **✅ APPROVED**
- **Clasificación**: `FORMAL_EVALUATION`
- **Modo**: `full` · **Versión de spec**: `1.9.0`
- **Commit evaluado**: `ab9db916b8cc0fd54b2989f47b2713f154f55e84`
- **Gatekeeper**: `0.4.8` sobre `google-antigravity-sdk`
- **Fecha**: `2026-12-16T20:35:03+00:00`

## 1. Pre-flight determinista
| Check | Estado | Exit | Duración (s) |
| :--- | :---: | :---: | ---: |
| Linter (ruff) | `PASS` | 0 | 0.0 |
| Formato (ruff format) | `PASS` | 0 | 0.0 |
| Tipos (mypy) | `PASS` | 0 | 3.2 |
| Fronteras de arquitectura | `PASS` | None | 0.0 |
| Tests unitarios, de integración y PBT con cobertura | `PASS` | 0 | 53.5 |
| SAST (bandit) | `PASS` | 0 | 0.5 |
| Dependencias vulnerables (pip-audit) | `PASS` | 0 | 3.2 |

## 2. Resumen
| Métrica | Valor |
| :--- | :---: |
| Cláusulas EARS verificadas | 13 / 13 |
| Propiedades PBT verificadas | 5 / 5 |
| Hallazgos CRITICAL / HIGH | 0 / 0 |
| Hallazgos MEDIUM / LOW | 0 / 0 |
| Auditores con error | 0 |

## 3. Trazabilidad de requisitos
| Requisito | Estado | Implementación | Tests | Brecha |
| :---: | :---: | :--- | :--- | :--- |
| `REQ-01.1` | `VERIFIED` | `src/alta_personas/modules/personas/presentation/router.py:130-213`, `src/alta_personas/modules/personas/presentation/schemas.py:19-94`, `src/alta_personas/modules/personas/application/alta_persona.py:28-66`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:23-60`, `src/alta_personas/modules/personas/infrastructure/tabla_personas.py:9-20` | `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_alta_valida_ida_y_vuelta`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_persona_responde_201`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_sin_email`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_pasaporte_valido`, `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_crea_persona`, `tests/integration/test_cr_findings.py::TestCR13UnitPostconditions::test_alta_confirma_y_verifica_fila` | — |
| `REQ-01.2` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:48-77`, `src/alta_personas/modules/personas/application/dto.py:45-56`, `src/alta_personas/modules/personas/presentation/router.py:206-213` | `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_alta_valida_ida_y_vuelta`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_persona_responde_201`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_sin_email`, `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_crea_persona` | — |
| `REQ-01.3` | `VERIFIED` | `src/alta_personas/modules/personas/infrastructure/tabla_personas.py:9-20`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:42-56`, `src/alta_personas/modules/personas/domain/persona.py:57-63`, `src/alta_personas/shared/web/problem.py:80-89` | `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_secuencia_conserva_primera_alta`, `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_mismo_numero_con_tipos_distintos_no_es_duplicado`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_duplicado_responde_409`, `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_documento_duplicado_lanza_error` | — |
| `REQ-01.4` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:61-66`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:62-64` | `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_secuencia_conserva_primera_alta`, `tests/integration/test_cr_findings.py::TestCR13UnitPostconditions::test_duplicado_conserva_primera_fila` | — |
| `REQ-01.5` | `VERIFIED` | `src/alta_personas/modules/personas/presentation/router.py:36-193`, `src/alta_personas/modules/personas/presentation/schemas.py:19-94`, `src/alta_personas/modules/personas/domain/persona.py:48-54`, `src/alta_personas/modules/personas/domain/persona.py:66-83`, `src/alta_personas/shared/web/problem.py:80-89` | `tests/properties/test_persona_alta_pbt.py::TestProp03MayoriaEdad::test_umbral_de_mayoria_de_edad`, `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_familias_invalidas_no_mutan_ni_reflejan`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_entrada_invalida_responde_422`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_menor_de_edad_responde_422`, `tests/integration/test_remediacion_gate2.py::TestPrecedenciaConDuplicado::test_menor_de_edad_con_documento_duplicado_responde_422`, `tests/integration/test_remediacion_gate2.py::TestPrecedenciaConDuplicado::test_entrada_invalida_con_documento_duplicado_responde_422` | — |
| `REQ-01.6` | `VERIFIED` | `src/alta_personas/modules/personas/presentation/router.py:139-193`, `src/alta_personas/modules/personas/application/alta_persona.py:45-63` | `tests/properties/test_persona_alta_pbt.py::TestProp03MayoriaEdad::test_umbral_de_mayoria_de_edad`, `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_familias_invalidas_no_mutan_ni_reflejan`, `tests/integration/test_remediacion_gate2.py::TestPrecedenciaConDuplicado::test_menor_de_edad_con_documento_duplicado_responde_422`, `tests/integration/test_remediacion_gate2.py::TestPrecedenciaConDuplicado::test_entrada_invalida_con_documento_duplicado_responde_422` | — |
| `REQ-01.7` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:28-49`, `src/alta_personas/shared/web/problem.py:80-89`, `src/alta_personas/modules/personas/presentation/router.py:42-72`, `src/alta_personas/modules/personas/presentation/router.py:146-193`, `src/alta_personas/modules/personas/domain/persona.py:48-54` | `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_familias_invalidas_no_mutan_ni_reflejan` | — |
| `REQ-01.8` | `VERIFIED` | `src/alta_personas/shared/web/correlation.py:104-116`, `src/alta_personas/shared/web/correlation.py:159-164`, `src/alta_personas/shared/web/problem.py:52-63`, `src/alta_personas/shared/db.py:48-53`, `src/alta_personas/modules/personas/domain/persona.py:43-45` | `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores`, `tests/integration/test_persona_alta_api.py::TestLogsSinDatos::test_log_no_contiene_datos_personales`, `tests/integration/test_cr_findings.py::TestCR05PathTemplateFallback::test_ruta_no_resuelta_usa_etiqueta_constante`, `tests/unit/test_persona_dominio.py::TestPersona::test_repr_no_contiene_datos_personales` | — |
| `REQ-01.9` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:28-49`, `src/alta_personas/shared/web/problem.py:66-120`, `src/alta_personas/shared/web/correlation.py:86-102`, `src/alta_personas/modules/personas/domain/persona.py:48-63` | `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_datos_no_aparecen_en_error_409`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_404_no_refleja_query_ni_headers`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_405_no_refleja_datos` | — |
| `REQ-01.10` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:44-49`, `src/alta_personas/shared/web/correlation.py:35-61` | `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores`, `tests/integration/test_persona_alta_api.py::TestCorrelacionPeticiones::test_correlation_id_ignora_enviado`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_404_no_refleja_query_ni_headers`, `tests/integration/test_remediacion_gate2.py::Test405Y413ConAllow::test_405_no_refleja_en_cuerpo_encabezados_ni_logs` | — |
| `REQ-01.11` | `VERIFIED` | `src/alta_personas/shared/web/correlation.py:72-82`, `src/alta_personas/shared/web/problem.py:52-74`, `src/alta_personas/shared/web/problem.py:114-120` | `tests/integration/test_cr_findings.py::TestCR05LogOn500::test_500_emite_log_con_correlation_id`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_falla_inesperada_revierte_y_responde_500_seguro`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_integrity_error_de_clave_primaria_responde_500_y_no_agrega_fila`, `tests/integration/test_remediacion_gate2.py::TestErrorInternoNoLlegaAlServidorASGI::test_falla_inesperada_no_se_relanza_ni_registra_traceback`, `tests/integration/test_asgi_operational.py::test_500_bajo_uvicorn_no_registra_traceback_ni_mensaje` | — |
| `REQ-01.12` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:61-66`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:62-64` | `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_error_revierte`, `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_error_no_persiste`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_falla_inesperada_revierte_y_responde_500_seguro`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_integrity_error_de_clave_primaria_responde_500_y_no_agrega_fila` | — |
| `REQ-01.13` | `VERIFIED` | `docs/uvicorn-command.md:1-5`, `src/alta_personas/main.py:1-6`, `src/alta_personas/app.py:65-73` | `tests/integration/test_asgi_operational.py::test_comando_uvicorn_sirve_sin_logs_de_acceso_ni_telemetria_externa` | — |

## 4. Propiedades de correctitud
| Propiedad | Estado | Tests | Notas |
| :---: | :---: | :--- | :--- |
| `PROP-01` | `VERIFIED` | `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_alta_valida_ida_y_vuelta`, `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_limite_bisiesto_no_incluye_adulto_del_dia_siguiente` | — |
| `PROP-02` | `VERIFIED` | `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_secuencia_conserva_primera_alta`, `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_mismo_numero_con_tipos_distintos_no_es_duplicado` | — |
| `PROP-03` | `VERIFIED` | `tests/properties/test_persona_alta_pbt.py::TestProp03MayoriaEdad::test_umbral_de_mayoria_de_edad` | — |
| `PROP-04` | `VERIFIED` | `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_familias_invalidas_no_mutan_ni_reflejan` | — |
| `PROP-05` | `VERIFIED` | `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores` | — |

## 5. Hallazgos
Sin hallazgos.
