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
| D. Pista 1 (D1 a D9) | | | | |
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

## Decisiones del ciclo

- **Stack.** Python + SQLite, el del framework. En la primera instrucción se pidió Node.js + SQLite; la persona lo reemplazó por el stack por defecto en la misma consigna.
- **Steering redactado por el agente.** La skill dice que el agente no escribe el steering. En este ciclo la persona lo pidió con datos ficticios y aprobó el contenido antes de escribirlo. Solo se completó `product.md`; `tech.md` y `security-policies.md` quedaron como los genera `init_project`.
- **Repo público.** Para poder aplicar B7 (H5).
- **Recorte del steering para una Feature XS** (antes de D1). El objetivo del ciclo es probar el Gate 2 completo, y con el steering entero el alta sería talla S (guía 20 §11.1). Se recortó según §11.2: fuera de alcance la autenticación JWT, los roles, BOLA, la idempotencia y la trazabilidad por actor; la unicidad del Documento pasó a ser global. Feature `FEAT-000-persona-alta`, talla XS. Redacta la spec `claude-opus-5.5` (anthropic) y la audita `gpt-5.6-terra` (openai), distintos de la familia del constructor (`glm-5`, zhipu).
