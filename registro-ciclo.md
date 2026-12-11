# Registro del ciclo `alta-personas`

Guía: `Factory/Analyze/20-guia-proyecto-nuevo-hasta-el-gate-2.md`. Día 0 ejecutado con la skill `sfgf-dia-cero` de SF-GF (`main`, `f678e85`). Tooling SF-GF `0.6.0`. Gatekeeper `esotomayor-sms/SF-GF`, tag `0.4.0`.

Modelos: constructor `glm-5` (zhipu), revisor A `claude-opus-5.5` (anthropic), revisor B `gpt-5.6-terra` (openai). Auditores del Gate 2: `GATEKEEPER_MODEL=gemini-3.8-flash`. Modo de firma del Gate 1: `delegado`.

| Fase y paso | Resultado (`OK` / `FALLA` / `NO EJERCITADO`) | Duración | Texto exacto de errores y avisos | Hallazgo para el framework |
| :--- | :---: | :---: | :--- | :--- |
| A. Previos | OK | | `gh` con sesión de `esotomayor-sms`; identidad git configurada. Los tres `modelId` aparecen en los logs de Kiro: `glm-5` (2 usos), `claude-opus-5.5` (484), `gpt-5.6-terra` (1). | |
| B1. `init_project` | OK | | `[init] producto alta-personas creado en …/ciclo-pruebas/alta-personas` · `paquete alta_personas, rama main, árbol limpio` | |
| B2. Revisión del producto | OK | | `check_workflow`: `[workflow] constructor y revisores son de familias distintas.` `validar_workflow`: `0 errores, 4 avisos` (dos `fileCheck.path` que dependen de `{{worktree_path}}`; `design-consistency-check` y `aggregate-internal-reviews` sin `modelId`). `ruff`, `mypy` y `pytest` (1 test) pasan. | |
| B3. Steering | OK | | Commit `fae7b48 steering: contexto de alta-personas`. Lo redactó el agente con datos ficticios, a pedido de la persona y con su aprobación previa del contenido (ver «Decisiones del ciclo»). | |
| B4. Modo de firma | OK | | Commit `2e3e018 chore: modo de firma delegado del Gate 1`. | |
| B5. Repo, secretos y variables | OK con reintentos | | Repo creado antes por la persona (privado y vacío): se usó con `git remote add` y `git push`. `gh secret set` y `gh variable set`: `HTTP 500: Server Error` y `HTTP 502: Server Error`, repetidos; con reintentos quedaron cargados. `GATEKEEPER_MODEL` quedó cargada aunque el comando informó la falla. | H2, H3 |
| B6. CI en verde | FALLA, luego OK | | Corrida `48601106791` (primer push, 4 commits): `Seguridad` falla en Gitleaks: `[git] fatal: ambiguous argument '6c2ce4fbc8f069050865b2ac62117f5c04b40007^..fae7b4840e33d3d98a81a407a86542b88ea23daf': unknown revision or path not in the working tree.` · `##[error]ERROR: Unexpected exit code [1]`. El reintento del job (intento 2) falla igual. Corrida `48609486018` (commit vacío `ec121c9`): verde, pero Gitleaks corre con `--log-opts=-1`. Escaneo local del historial con gitleaks 8.24.3: `3 commits scanned` · `no leaks found`. `Gatekeeper clean-room` no corre en `main`. | H1, H4 |
| B7. Protección de `main` | FALLA, luego OK | | Repo privado en cuenta Free: `HTTP 403: Upgrade to GitHub Pro or make this repository public to enable this feature.` (protección de rama y rulesets). La persona hizo público el repo. Aplicado: los cuatro checks (con `Gatekeeper clean-room` por nombre, sin haber corrido), `strict`, revisión de CODEOWNERS con 1 aprobación, `enforce_admins=false`, sin force push ni borrado. | H4, H5, H6 |
| C1 a C3. Kiro carga steering, hooks y workflow | OK | | Verificado en el panel de Kiro IDE: 6 archivos de steering, 2 de hooks y `sf-gf-feature-delivery`. `/config` no existe en el IDE. | H7 |
| C4. `validar_workflow` | OK: 0 errores, 4 avisos | | Los mismos 4 avisos de B2. | |
| C5. Permiso `uv run` | | | | |
| D1. Rama de spec y Feature | OK | | `[spec] creada .kiro/specs/FEAT-000-persona-alta` · `[status] FEAT-000 → SPECIFYING` · `[metas] 1 Features válidas.` Talla XS tras el recorte del steering (PR #5). | |
| D2. Spec con Kiro Specs | OK con desvío | | El «+» del panel *Specs* no muestra «Feature» ni «Requirements-First»: abre el chat en modo Spec y las opciones las pregunta Kiro en el chat. Kiro escribió en la carpeta existente y copió `checklist-transversal.md`. No actualizó `spec_version` ni los contadores del meta (ningún script lo hace); se pusieron a mano `1.0.0`, 4 y 5. Redactor `claude-opus-5.5`. | H8, H9 |
| D3. `lint_spec` | OK | | `[lint_spec] FEAT-000-persona-alta: 4 cláusulas y 5 propiedades, sin errores.` | |
| D4. Analyze Requirements | OK con desvío | | El analizador rechaza el formato de SF-GF: exige encabezados en inglés (`## Introduction`, `### Requirement 1`, `**User Story:**`). Kiro analizó una copia temporal con esos encabezados: 0 hallazgos. Registrado con esa fuente. CLR-01 a CLR-05 aceptadas por el cliente (delegado). | H10 |
| D5. Commit del contrato | OK | | `b3fdf3e`, rebasado a `0b60274` sobre la recopia de la skill. | |
| D6. Auditoría spec-only, ronda 1 | 9 bloqueantes | | Con la skill y un sub-agente: la prueba de aislamiento dio `LEIDO` para `tasks.md` (fuera del clean-room) y el sub-agente corrió con `claude-opus-5.5`, no con su `model` (`gpt-5.6-terra`, conteo en logs 1 → 1). La skill paró. Repetida por ventana sobre el clean-room con `gpt-5.6-terra` (conteo 1 → 14): `CRITICAL 0, HIGH 9, MEDIUM 5, LOW 0`. Registrada en `3b78979`. | H11, H12, H13 |
| D7. Corrección, ronda 1 | OK | | `ec8833f`: dominios de `PROP-01` y `PROP-03`, todos los largos de PASAPORTE, el Documento como par en «Datos de la Persona», mutaciones de `PROP-04` en `PROP-05`, verificaciones de `charset`, del `500` sin datos y del Identificador de correlación, y `CLR-04` sin garantía concurrente (decisión del cliente). Los 4 MEDIUM de atomicidad se dejan (tope XS). Invalida el análisis y la auditoría: se repiten D4 a D6. | |
| D8 y D9. Firmas y PR de spec | | | | |
| E. Pista 2 (E1 a E5) | | | | |
| F. Push, PR y Gate 2 | | | | |

## Hallazgos para el framework

Documentados en SF-GF, rama `docs/hallazgos-dia-cero-alta-personas` (skill `sfgf-dia-cero` y `templates/tooling/github/README.md`).

- **H1. Gitleaks falla en el primer push y el Día 0 queda sin escanear en CI.** `gitleaks-action@v2` escanea `<primer commit>^..<último>` y el primer commit de un repo vacío no tiene padre. Volver a correr el job repite el rango. El push siguiente pasa, pero solo escanea sus propios commits. Corregido en SF-GF, rama `fix/gitleaks-primer-push` (`9600112`): gitleaks 8.24.3 con SHA-256 verificado sobre todo el historial. Recopiado al producto en el PR #2, con los cinco checks en verde (5 commits escaneados, `no leaks found`). Probado también sobre el primer push de dos commits a un repo vacío (`esotomayor-sms/sfgf-prueba-primer-push`, producto generado con `init_project`, corrida `48675122552`): checksum `OK`, `2 commits scanned`, `no leaks found`.
- **H2. La API de GitHub devolvió 5xx al cargar secretos y variables.** `HTTP 500` en `actions/secrets/GATEKEEPER_REPO` y `HTTP 502` en `actions/variables`, con githubstatus.com en «operational». Un comando que informó la falla dejó el valor cargado. La skill no preveía reintentos ni la verificación posterior.
- **H3. La skill solo contemplaba crear el repo.** Ante un repo existente decía «pará y preguntá». El caso de un repo vacío creado por la persona no estaba descrito.
- **H4. `Gatekeeper clean-room` no corre en `main`.** `gate.yml` corre solo en `pull_request`. La skill y la guía 20 esperan los cuatro checks después de la primera corrida; en el Día 0 aparecen tres.
- **H5. B7 no se puede aplicar en un repo privado de una cuenta Free.** Se resolvió haciendo público el repo.
- **H6. Con una sola cuenta, la revisión de CODEOWNERS bloquea todos los merges.** GitHub no deja aprobar el PR propio. Cada merge necesita la opción de admin, que también saltea los checks. Es el caso del modo `delegado`.
- **H7. `/config` no existe en Kiro IDE.** La skill lo pedía sin distinguir cliente; la guía 20 dice «`/config` (CLI) o el panel».
- **H8. La guía 20 describe mal la creación de una spec en el IDE.** El «+» de *Specs* abre el chat en modo Spec; «Feature» y «Requirements-First» los pregunta Kiro en el chat (documentación de Kiro, *Specs*).
- **H9. Nadie actualiza `ears_clauses_count` ni `pbt_properties_count`.** `new_feature` los pone en 0 y ningún script los recalcula; `lint_spec` ya cuenta cláusulas y propiedades.
- **H10. Analyze Requirements rechaza el formato de spec de SF-GF.** Exige encabezados en inglés. El análisis registrado se hizo sobre una copia reformateada, no sobre el `requirements.md` real.
- **H11. En Kiro IDE 1.7.2 un agente propio delegado no respeta `model` ni `permissions`.** Con workflows habilitados se lanza como corrida de workflow (`agent://…`). Por eso la skill `sfgf-auditar-spec` pasó a la ventana sobre el clean-room (SF-GF `1d98818`).
- **H12. El clean-room de la receta no incluía `checklist-transversal.md`**, que `requirements.md` enlaza: el auditor lo marcó como faltante (falso positivo MEDIUM). Corregido en SF-GF `1d98818`.
- **H13. `registrar_auditoria_spec` compara la familia del auditor contra una sola.** La del `wf-coder` o la de `--familia-constructor`, no las dos. La skill compara contra el constructor y el redactor; el script queda sin cambiar.

## Decisiones del ciclo

- **Stack.** Python + SQLite, el del framework. En la primera instrucción se pidió Node.js + SQLite; la persona lo reemplazó por el stack por defecto en la misma consigna.
- **Steering redactado por el agente.** La skill dice que el agente no escribe el steering. En este ciclo la persona lo pidió con datos ficticios y aprobó el contenido antes de escribirlo. Solo se completó `product.md`; `tech.md` y `security-policies.md` quedaron como los genera `init_project`.
- **Repo público.** Para poder aplicar B7 (H5).
- **Recorte del steering para una Feature XS** (antes de D1). El objetivo del ciclo es probar el Gate 2 completo, y con el steering entero el alta sería talla S (guía 20 §11.1). Se recortó según §11.2: fuera de alcance la autenticación JWT, los roles, BOLA, la idempotencia y la trazabilidad por actor; la unicidad del Documento pasó a ser global. Feature `FEAT-000-persona-alta`, talla XS. Redacta la spec `claude-opus-5.5` (anthropic) y la audita `gpt-5.6-terra` (openai), distintos de la familia del constructor (`glm-5`, zhipu).
