# Reporte del Gate 2 — `FEAT-000`

- **Veredicto**: **❌ REJECTED**
- **Clasificación**: `FORMAL_EVALUATION`
- **Modo**: `full` · **Versión de spec**: `1.9.0`
- **Commit evaluado**: `152d9c0680927a7304c588c03a5c560ad96b3890`
- **Gatekeeper**: `0.4.8` sobre `google-antigravity-sdk`
- **Fecha**: `2026-12-16T19:46:18+00:00`

## 1. Pre-flight determinista
| Check | Estado | Exit | Duración (s) |
| :--- | :---: | :---: | ---: |
| Linter (ruff) | `PASS` | 0 | 0.0 |
| Formato (ruff format) | `PASS` | 0 | 0.0 |
| Tipos (mypy) | `PASS` | 0 | 2.5 |
| Fronteras de arquitectura | `PASS` | None | 0.0 |
| Tests unitarios, de integración y PBT con cobertura | `PASS` | 0 | 39.6 |
| SAST (bandit) | `PASS` | 0 | 0.5 |
| Dependencias vulnerables (pip-audit) | `PASS` | 0 | 2.1 |

## 2. Resumen
| Métrica | Valor |
| :--- | :---: |
| Cláusulas EARS verificadas | 11 / 13 |
| Propiedades PBT verificadas | 5 / 5 |
| Hallazgos CRITICAL / HIGH | 2 / 1 |
| Hallazgos MEDIUM / LOW | 6 / 4 |
| Auditores con error | 0 |

## 3. Trazabilidad de requisitos
| Requisito | Estado | Implementación | Tests | Brecha |
| :---: | :---: | :--- | :--- | :--- |
| `REQ-01.1` | `PARTIAL` | `src/alta_personas/modules/personas/presentation/router.py:126-217`, `src/alta_personas/modules/personas/presentation/schemas.py:19-94`, `src/alta_personas/modules/personas/application/alta_persona.py:28-77`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:23-60`, `src/alta_personas/modules/personas/infrastructure/tabla_personas.py:9-20` | `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_alta_valida_ida_y_vuelta`, `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_limite_bisiesto_no_incluye_adulto_del_dia_siguiente`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_persona_responde_201`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_sin_email`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_pasaporte_valido`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_content_type_con_charset_responde_201`, `tests/integration/test_cr_findings.py::TestCR13UnitPostconditions::test_alta_confirma_y_verifica_fila`, `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_crea_persona`, `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_sin_email` | _validar_content_type en src/alta_personas/modules/personas/presentation/router.py:74-95 solo acepta parámetros token=token y rechaza con 422 parámetros HTTP válidos con quoted-string (ej. application/json; charset="utf-8"), incumpliendo "parámetros sintácticamente válidos se ignoran" de requirements.md §1.1. |
| `REQ-01.2` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:48-77`, `src/alta_personas/modules/personas/application/dto.py:45-56`, `src/alta_personas/modules/personas/presentation/router.py:213-217`, `src/alta_personas/shared/web/correlation.py:49-57` | `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_alta_valida_ida_y_vuelta`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_persona_responde_201`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_sin_email`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_pasaporte_valido`, `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_crea_persona` | — |
| `REQ-01.3` | `VERIFIED` | `src/alta_personas/modules/personas/infrastructure/tabla_personas.py:19-19`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:45-54`, `src/alta_personas/modules/personas/domain/persona.py:57-63`, `src/alta_personas/shared/web/problem.py:54-63` | `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_secuencia_conserva_primera_alta`, `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_mismo_numero_con_tipos_distintos_no_es_duplicado`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_alta_duplicado_responde_409`, `tests/integration/test_cr_findings.py::TestCR14MismoNumeroDistintoTipo::test_mismo_numero_distinto_tipo_es_valida`, `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_documento_duplicado_lanza_error`, `tests/unit/test_persona_dominio.py::TestErroresDeDominio::test_documento_duplicado_error_atributos` | — |
| `REQ-01.4` | `VERIFIED` | `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:42-56`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:62-64`, `src/alta_personas/modules/personas/application/alta_persona.py:61-66` | `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_secuencia_conserva_primera_alta`, `tests/integration/test_cr_findings.py::TestCR13UnitPostconditions::test_duplicado_conserva_primera_fila` | — |
| `REQ-01.5` | `PARTIAL` | `src/alta_personas/modules/personas/presentation/router.py:34-197`, `src/alta_personas/modules/personas/presentation/schemas.py:19-94`, `src/alta_personas/modules/personas/domain/persona.py:48-54`, `src/alta_personas/modules/personas/domain/persona.py:66-83`, `src/alta_personas/shared/web/problem.py:54-63` | `tests/properties/test_persona_alta_pbt.py::TestProp03MayoriaEdad::test_umbral_de_mayoria_de_edad`, `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_familias_invalidas_no_mutan_ni_reflejan`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_entrada_invalida_responde_422`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_menor_de_edad_responde_422`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_content_type_invalido_responde_422`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_content_type_ausente_responde_422`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_content_type_demasiado_largo_responde_422`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_query_param_responde_422`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_clave_extra_responde_422`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_email_invalido_responde_422`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_email_null_explicito_responde_422`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_fecha_nacimiento_anterior_1900_responde_422`, `tests/integration/test_cr_findings.py::TestCR03ContentTypeValidation::test_content_type_parametro_malformado_arroba_responde_422`, `tests/integration/test_cr_findings.py::TestCR03ContentTypeValidation::test_content_type_parametro_sin_valor_responde_422`, `tests/integration/test_cr_findings.py::TestCR03ContentTypeValidation::test_content_type_parametro_valor_multiple_igual_responde_422`, `tests/integration/test_cr_findings.py::TestCR04UTF16Rejection::test_cuerpo_utf16_responde_422`, `tests/integration/test_cr_findings.py::TestCR04UTF16Rejection::test_cuerpo_utf32_responde_422`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_json_no_objeto_responde_422`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_json_string_responde_422`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_claves_duplicadas_responde_422`, `tests/unit/test_persona_dominio.py::TestExigirMayoriaDeEdad::test_menor_de_18_anos_lanza_error`, `tests/unit/test_persona_dominio.py::TestExigirMayoriaDeEdad::test_nacido_29_febrero_cumple_1_marzo` | La lógica en AltaPersona.ejecutar valida mayoría de edad antes de insertar, pero no existe ningún test que verifique la precedencia declarada en design.md §4 y requirements.md §3 para el caso menor de edad + Documento duplicado (debe responder 422 ENTRADA_INVALIDA y no 409 DOCUMENTO_DUPLICADO). |
| `REQ-01.6` | `VERIFIED` | `src/alta_personas/modules/personas/presentation/router.py:135-197`, `src/alta_personas/modules/personas/application/alta_persona.py:45-45` | `tests/properties/test_persona_alta_pbt.py::TestProp03MayoriaEdad::test_umbral_de_mayoria_de_edad`, `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_familias_invalidas_no_mutan_ni_reflejan` | — |
| `REQ-01.7` | `VERIFIED` | `src/alta_personas/modules/personas/presentation/router.py:34-197`, `src/alta_personas/modules/personas/domain/persona.py:48-54`, `src/alta_personas/shared/web/problem.py:28-63` | `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_familias_invalidas_no_mutan_ni_reflejan`, `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores` | — |
| `REQ-01.8` | `VERIFIED` | `src/alta_personas/shared/web/correlation.py:93-105`, `src/alta_personas/shared/web/problem.py:90-97`, `src/alta_personas/shared/db.py:50-55`, `src/alta_personas/modules/personas/domain/persona.py:43-45` | `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores`, `tests/integration/test_persona_alta_api.py::TestLogsSinDatos::test_log_no_contiene_datos_personales`, `tests/integration/test_cr_findings.py::TestCR05PathTemplateFallback::test_ruta_no_resuelta_usa_etiqueta_constante`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_falla_inesperada_revierte_y_responde_500_seguro`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_integrity_error_de_clave_primaria_responde_500_y_no_agrega_fila`, `tests/unit/test_persona_dominio.py::TestPersona::test_repr_no_contiene_datos_personales` | — |
| `REQ-01.9` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:28-104`, `src/alta_personas/shared/web/correlation.py:76-91`, `src/alta_personas/modules/personas/presentation/router.py:34-197` | `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores`, `tests/integration/test_persona_alta_api.py::TestAltaPersonaAPI::test_datos_no_aparecen_en_error_409`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_falla_inesperada_revierte_y_responde_500_seguro`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_integrity_error_de_clave_primaria_responde_500_y_no_agrega_fila`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_404_no_refleja_query_ni_headers`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_405_no_refleja_datos` | — |
| `REQ-01.10` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:43-48`, `src/alta_personas/shared/web/correlation.py:31-31`, `src/alta_personas/shared/web/correlation.py:54-56` | `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores`, `tests/integration/test_cr_findings.py::TestCR16MissingCases::test_404_no_refleja_query_ni_headers`, `tests/integration/test_persona_alta_api.py::TestCorrelacionPeticiones::test_correlation_id_ignora_enviado` | — |
| `REQ-01.11` | `VERIFIED` | `src/alta_personas/shared/web/problem.py:87-104`, `src/alta_personas/shared/web/correlation.py:32-32`, `src/alta_personas/shared/web/correlation.py:68-72` | `tests/integration/test_cr_findings.py::TestCR05LogOn500::test_500_emite_log_con_correlation_id`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_falla_inesperada_revierte_y_responde_500_seguro`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_integrity_error_de_clave_primaria_responde_500_y_no_agrega_fila` | — |
| `REQ-01.12` | `VERIFIED` | `src/alta_personas/modules/personas/application/alta_persona.py:61-66`, `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py:62-64` | `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_falla_inesperada_revierte_y_responde_500_seguro`, `tests/integration/test_cr_findings.py::TestCR15Forced500Errors::test_integrity_error_de_clave_primaria_responde_500_y_no_agrega_fila`, `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_error_revierte`, `tests/unit/test_alta_persona_servicio.py::TestAltaPersona::test_alta_persona_error_no_persiste` | — |
| `REQ-01.13` | `VERIFIED` | `docs/uvicorn-command.md:1-6`, `src/alta_personas/main.py:1-6`, `src/alta_personas/app.py:65-73` | `tests/integration/test_asgi_operational.py::test_comando_uvicorn_sirve_sin_logs_de_acceso_ni_telemetria_externa` | — |

## 4. Propiedades de correctitud
| Propiedad | Estado | Tests | Notas |
| :---: | :---: | :--- | :--- |
| `PROP-01` | `VERIFIED` | `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_alta_valida_ida_y_vuelta`, `tests/properties/test_persona_alta_pbt.py::TestProp01IdaVuelta::test_limite_bisiesto_no_incluye_adulto_del_dia_siguiente` | — |
| `PROP-02` | `VERIFIED` | `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_secuencia_conserva_primera_alta`, `tests/properties/test_persona_alta_pbt.py::TestProp02UnicidadDocumento::test_mismo_numero_con_tipos_distintos_no_es_duplicado` | — |
| `PROP-03` | `VERIFIED` | `tests/properties/test_persona_alta_pbt.py::TestProp03MayoriaEdad::test_umbral_de_mayoria_de_edad` | — |
| `PROP-04` | `VERIFIED` | `tests/properties/test_persona_alta_pbt.py::TestProp04RechazoSinMutacion::test_familias_invalidas_no_mutan_ni_reflejan` | — |
| `PROP-05` | `VERIFIED` | `tests/properties/test_persona_alta_pbt.py::TestProp05DatosPersonalesFueraLogs::test_datos_personales_fuera_de_logs_y_errores` | — |

## 5. Hallazgos
### [CRITICAL] `GK-TRACE-001` — Cláusula REQ-01.1 en estado PARTIAL
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `REQ-01.1`
- **Ubicación**: `spec`
- **Evidencia**: _validar_content_type en src/alta_personas/modules/personas/presentation/router.py:74-95 solo acepta parámetros token=token y rechaza con 422 parámetros HTTP válidos con quoted-string (ej. application/json; charset="utf-8"), incumpliendo "parámetros sintácticamente válidos se ignoran" de requirements.md §1.1.
- **Remediación**: Implementar la cláusula y agregar un test que falle si se rompe.

### [CRITICAL] `GK-TRACE-002` — Cláusula REQ-01.5 en estado PARTIAL
- **Dimensión**: `GATEKEEPER` · **Regla o requisito**: `REQ-01.5`
- **Ubicación**: `spec`
- **Evidencia**: La lógica en AltaPersona.ejecutar valida mayoría de edad antes de insertar, pero no existe ningún test que verifique la precedencia declarada en design.md §4 y requirements.md §3 para el caso menor de edad + Documento duplicado (debe responder 422 ENTRADA_INVALIDA y no 409 DOCUMENTO_DUPLICADO).
- **Remediación**: Implementar la cláusula y agregar un test que falle si se rompe.

### [MEDIUM] `AGY-FUNC-001` — Content-Type rechaza parámetros HTTP válidos con quoted-string
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `REQ-01.1`
- **Ubicación**: `src/alta_personas/modules/personas/presentation/router.py` (líneas `74-95`)
- **Evidencia**: En `_validar_content_type` (líneas 81-87), la regex `param_ptn = re.compile(f"^{tchar}+={tchar}+$")` exige que el valor del parámetro sea un token sin comillas, por lo que rechaza con 422 encabezados RFC 9110 válidos como `application/json; charset="utf-8"`. Además `requirements.md` §1.1 y `design.md` §3.2 establecen que "parámetros sintácticamente válidos se ignoran".
- **Remediación**: Ampliar la validación de parámetros en `_validar_content_type` para aceptar valores `token` o `quoted-string` válidos según HTTP (RFC 9110 §5.6.6) y rechazar parámetros vacíos entre `;`.

### [MEDIUM] `AGY-FUNC-002` — Falta prueba de precedencia entre menor de edad (422) y documento duplicado (409)
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `REQ-01.5`
- **Ubicación**: `tests/integration/test_persona_alta_api.py` (líneas `154-173`)
- **Evidencia**: `design.md` §4 requiere verificar explícitamente la precedencia (`menor de edad y duplicado a la vez dan 422`). Ningún test en `tests/` envía una Persona menor de edad con un Documento ya registrado: `test_menor_de_edad_responde_422` usa una BD vacía y `PROP-05` (`test_persona_alta_pbt.py:1018-1020`) filtra `documento_menor != documento`. Si `AltaPersona.ejecutar` invirtiera el orden entre `agregar` y `exigir_mayoria_de_edad`, ningún test fallaría.
- **Remediación**: Agregar un test de integración que registre primero una Persona mayor de edad y luego envíe otro POST /personas con el mismo Documento y `fecha_nacimiento` menor de edad, verificando respuesta 422 con `code = ENTRADA_INVALIDA` y sin modificar la fila existente.

### [MEDIUM] `AGY-FUNC-003` — Faltan pruebas de arranque ante AP_DATABASE_URL inválida
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `REQ-01.8`
- **Ubicación**: `src/alta_personas/shared/db.py` (líneas `40-57`)
- **Evidencia**: `design.md` §4 exige verificar que el error de arranque con `AP_DATABASE_URL` inválido (prefijo distinto de `sqlite:` y URLs `sqlite:` mal formadas con componentes tipo credenciales como `sqlite://usuario:MRK...@host/x`) no incluye el valor ni lo registra en logs. La búsqueda en `tests/` y el reporte de cobertura (`shared/db.py` líneas 41 y 56-57 y `shared/settings.py` líneas 31-32 sin cubrir) muestran que estas rutas no tienen ningún test.
- **Remediación**: Agregar pruebas unitarias o de integración que invoquen `Settings` + `crear_engine` / `crear_app` con una URL no `sqlite:` y con `sqlite://usuario:MRK...@host/x`, verificando `ConfiguracionInvalida` sin el valor ni en la excepción ni en los logs capturados.

### [LOW] `AGY-FUNC-004` — El test de 405 no verifica encabezados ni logs, y 405/413 omiten Allow: POST
- **Dimensión**: `FUNCTIONAL_SPEC` · **Regla o requisito**: `REQ-01.10`
- **Ubicación**: `tests/integration/test_cr_findings.py` (líneas `789-807`)
- **Evidencia**: `TestCR16MissingCases.test_405_no_refleja_datos` solo valida `response.text`, omitiendo verificar `response.headers` y logs capturados como indica `design.md` §4. Adicionalmente, `design.md` §3.2 menciona `Allow: POST` junto a 413, mientras `problem.py:76-85` (405) y `correlation.py:76-91` (413) no emiten encabezado `Allow`.
- **Remediación**: Extender `test_405_no_refleja_datos` para asertar que los marcadores tampoco aparecen en `response.headers` ni en los logs de `alta_personas`.

### [MEDIUM] `AGY-QUAL-001` — Falta prueba unitaria para AP_DATABASE_URL inválida sin exposición del valor
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `testing-tdd.md §4.2`
- **Ubicación**: `src/alta_personas/shared/db.py` (líneas `40-58`)
- **Evidencia**: design.md §4 exige probar que el error de arranque con AP_DATABASE_URL inválido (prefijo distinto de 'sqlite:' o URL 'sqlite:' mal formada con credenciales como 'sqlite://usuario:MRK...@host/x') no contiene el valor ni aparece en los logs. Al ejecutar pytest --hypothesis-profile=gate --cov=src, las líneas 41 y 56-57 de src/alta_personas/shared/db.py quedaron sin cobertura (88%) y no existen tests en tests/ que invoquen crear_engine o verifiquen ConfiguracionInvalida.
- **Remediación**: Agregar pruebas unitarias en tests/unit/ que llamen a crear_engine con Settings de prefijo distinto de 'sqlite:' y con URL 'sqlite:' mal formada que incluya credenciales marcadas, verificando que se lanza ConfiguracionInvalida sin exponer el marcador en el mensaje ni en los logs.

### [LOW] `AGY-QUAL-002` — Chequeo de tamaño de cuerpo duplicado e inalcanzable en el router
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `structure.md §3`
- **Ubicación**: `src/alta_personas/modules/personas/presentation/router.py` (líneas `153-161`)
- **Evidencia**: MiddlewareCorrelacion en src/alta_personas/shared/web/correlation.py (líneas 35-45) ya rechaza cuerpos mayores a 8192 bytes con 413 antes de invocar la app. En src/alta_personas/modules/personas/presentation/router.py (líneas 31 y 153-161) se duplica _MAX_CUERPO = 8192 y la respuesta 413, dejando la rama sin cobertura (98% en router.py). Asimismo, logger definido en router.py (línea 22) y en shared/db.py (línea 17) no se utiliza.
- **Remediación**: Remover el chequeo duplicado de tamaño en router.py (o compartir la constante LIMITE_CUERPO si se mantiene como defensa probada) y eliminar las variables logger sin uso en router.py y shared/db.py.

### [LOW] `AGY-QUAL-003` — Marcas @pytest.mark.req desactualizadas respecto a la numeración v1.3.0
- **Dimensión**: `QUALITY_ARCH` · **Regla o requisito**: `testing-tdd.md §4.1`
- **Ubicación**: `tests/unit/test_alta_persona_servicio.py` (líneas `94-156`)
- **Evidencia**: En tests/unit/test_alta_persona_servicio.py, test_alta_persona_menor_de_edad_lanza_error (línea 94) está etiquetado con FEAT-000:REQ-01.3 en lugar de REQ-01.5, y test_alta_persona_confirma_una_sola_vez (línea 140) usa REQ-01.4 (no-persistencia ante duplicado) en lugar de REQ-01.1/REQ-01.12. El mismo desfase aparece en tests/unit/test_persona_dominio.py (líneas 124-159) y faltan marcas @pytest.mark.req en tests de tests/integration/test_persona_alta_api.py (líneas 348-385, 406-425, 542-654).
- **Remediación**: Actualizar las marcas @pytest.mark.req en test_alta_persona_servicio.py y test_persona_dominio.py a las cláusulas vigentes de requirements.md y agregar las marcas faltantes en test_persona_alta_api.py.

### [HIGH] `AGY-SEC-001` — El handler 500 permite que ServerErrorMiddleware relance excepciones hacia Uvicorn y registre tracebacks
- **Dimensión**: `SECURITY` · **Regla o requisito**: `security-policies.md#sec-pii-redaction`
- **Ubicación**: `src/alta_personas/shared/web/problem.py` (líneas `87-104`)
- **Evidencia**: registrar_handlers registra @app.exception_handler(Exception) (handler_500, líneas 87-104), que FastAPI/Starlette asigna a ServerErrorMiddleware. Después de ejecutar handler_500 y enviar el ProblemDetails 500, ServerErrorMiddleware.__call__ ejecuta incondicionalmente `raise exc`. Bajo el servidor ASGI documentado (`uvicorn alta_personas.main:app --no-access-log`), Uvicorn captura esa excepción relanzada en RequestResponseCycle.run_asgi y la registra con `exc_info=exc` en el logger `uvicorn.error`, exponiendo el traceback completo y el mensaje de la excepción (por ejemplo errores de SQLAlchemy/SQLite o UnicodeEncodeError). Las pruebas de 500 en `tests/integration/test_cr_findings.py` no lo detectan porque usan `TestClient(app, raise_server_exceptions=False)` y capturan solo el logger `alta_personas`, mientras que `tests/integration/test_asgi_operational.py` no provoca un 500 sobre Uvicorn.
- **Remediación**: Capturar las excepciones no controladas dentro de una capa de middleware ASGI propia (por ejemplo en `MiddlewareCorrelacion.__call__` o un middleware interno anterior a `ServerErrorMiddleware`), registrar únicamente `correlation_id` y `type(exc).__name__` sin `exc_info`, devolver la respuesta `500 ERROR_INTERNO` en formato `ProblemDetails` y no relanzar la excepción hacia Uvicorn.

### [MEDIUM] `AGY-SEC-002` — JSON con anidamiento profundo provoca RecursionError no capturado (500 en lugar de 422)
- **Dimensión**: `SECURITY` · **Regla o requisito**: `security-policies.md#sec-input-validation`
- **Ubicación**: `src/alta_personas/modules/personas/presentation/router.py` (líneas `163-172`)
- **Evidencia**: En `alta_persona` (líneas 163-172), `_parsear_json_sin_duplicados(body)` invoca `json.loads(body_str, object_pairs_hook=detectar_duplicados)` y el bloque `try` solo captura `(json.JSONDecodeError, ValueError)`. Una entrada por debajo del límite de 8.192 bytes con más de 1.000 niveles de anidamiento (por ejemplo `"[" * 1500 + "]" * 1500`, 3.000 bytes) supera el límite de recursión de Python y lanza `RecursionError`, devolviendo `500 ERROR_INTERNO` y activando el registro de errores internos en lugar de responder `422 ENTRADA_INVALIDA`.
- **Remediación**: Capturar `RecursionError` junto con `(json.JSONDecodeError, ValueError)` en `alta_persona` (línea 165) o convertirlo a `ValueError` dentro de `_parsear_json_sin_duplicados` para devolver `422 ENTRADA_INVALIDA`.

### [MEDIUM] `AGY-SEC-003` — El validador de email admite surrogates Unicode sueltos y provoca UnicodeEncodeError 500 en SQLite
- **Dimensión**: `SECURITY` · **Regla o requisito**: `security-policies.md#sec-input-validation`
- **Ubicación**: `src/alta_personas/modules/personas/presentation/schemas.py` (líneas `68-79`)
- **Evidencia**: Mientras `nombre` y `apellido` rechazan caracteres de categoría `C*` (incluida `Cs`) en `validar_sin_control` (líneas 60-66), `validar_email` (líneas 68-79) solo verifica `len(v) > 254` y `_REGEX_EMAIL.fullmatch(v)` (`\A[^@\s]+@[^@\s]+\Z`). Un payload JSON UTF-8 válido con un surrogate escapado en `email` (por ejemplo `"\\ud800@a.com"`) supera la validación de Pydantic y provoca que `sqlite3` lance `UnicodeEncodeError: 'utf-8' codec can't encode character ... surrogates not allowed` en `RepositorioPersonasSQL.agregar`, devolviendo `500 ERROR_INTERNO` en lugar de `422 ENTRADA_INVALIDA`.
- **Remediación**: En `EntradaAltaPersona.validar_email` (líneas 68-79), rechazar cadenas con surrogates sueltos (por ejemplo comprobando `v.encode("utf-8")` o `unicodedata.category(c) == "Cs"` y lanzando `ValueError`) antes de aceptar el campo.

### [LOW] `AGY-SEC-004` — Settings.desde_entorno no relanza errores de parseo de configuración con from None
- **Dimensión**: `SECURITY` · **Regla o requisito**: `security-policies.md#sec-startup-errors`
- **Ubicación**: `src/alta_personas/shared/settings.py` (líneas `21-24`)
- **Evidencia**: `Settings` configura `SecretStr` y `hide_input_in_errors=True` (líneas 16-19) y `crear_engine` en `src/alta_personas/shared/db.py` envuelve los errores de URL en `ConfiguracionInvalida(...) from None`; sin embargo, `Settings.desde_entorno` (líneas 21-24) ejecuta directamente `return cls()` sin capturar `ValidationError` de Pydantic para relanzar `ConfiguracionInvalida` con mensaje fijo y `from None` si falla la carga de variables de entorno.
- **Remediación**: Envolver `cls()` dentro de `Settings.desde_entorno` en un bloque `try ... except ValidationError` que lance `ConfiguracionInvalida` con un mensaje fijo y `from None`.
