---
name: sfgf-auditar-spec
description: Ejecuta la auditoría spec-only del Gate 1 de una Feature SF-GF con un sub-agente de Kiro (sfgf-auditor-spec) de otra familia de modelos, en un clean-room - verifica los previos y las familias, arma el clean-room, prueba el aislamiento, guarda el informe tal cual y lo registra con registrar_auditoria_spec. Usar cuando el usuario pida auditar la spec, hacer la auditoría spec-only o el paso D6 de una Feature.
---

# SF-GF · Auditoría spec-only del Gate 1 (vía Kiro, con sub-agente)

Automatiza la receta `.kiro/prompts/auditar-spec.md` (paso D6 de la guía 20). El auditor es el agente `.kiro/agents/sfgf-auditor-spec.md`: modelo fijado, solo la herramienta `read` y reglas que le niegan leer fuera del clean-room, escribir y ejecutar. Le devuelve el informe a esta sesión, que lo guarda **tal cual** y lo registra.

Es la vía Kiro: no usa clave de API y el aislamiento lo declara quien registra (`docs/07` §1.7 de SF-GF). La vía Gatekeeper (`sfgf-gatekeeper run --mode spec-only`, `docs/07` §2.3) es equivalente para `sign_gate1` y tiene más garantías, pero consume la clave de Gemini; esta skill no la ejecuta.

## Constantes

- Se ejecuta con Kiro abierto sobre **la raíz del producto**. Todos los comandos con `cwd` en esa raíz; no uses `cd`.
- `<FEAT>` es el ID (`FEAT-000`) y `<SPEC>` la carpeta (`.kiro/specs/FEAT-000-<slug>`).
- Raíz de los clean-rooms: `/tmp/sfgf-auditoria-spec/`. Es la única ruta que el agente auditor puede leer; si la cambiás, cambiá también sus `permissions`.
- Una verificación que falla se informa con el texto exacto y se para. No la repares editando `scripts/sfgf/` ni el agente: se corrigen en SF-GF.

## Paso 1. Parámetros

Pedí los que falten. No inventes ninguno.

| Parámetro | Regla |
| :--- | :--- |
| Feature | `<FEAT>`, con su carpeta en `.kiro/specs/` |
| Modelo que redactó el contrato | ID de `/model` del que escribió `requirements.md` y `design.md` (por ejemplo, el de la sesión de Kiro Specs) |
| Modelo del auditor | El `model` de `.kiro/agents/sfgf-auditor-spec.md`. Si la persona quiere otro, que lo cambie ella en ese archivo y lo commitee antes de seguir |

## Paso 2. Previos

```bash
git branch --show-current                         # spec/<FEAT>-<slug>
git status --porcelain -- <SPEC>                  # vacío: el contrato está commiteado
uv run python -m scripts.sfgf.lint_spec --feature <FEAT>                 # sin errores
uv run python -m scripts.sfgf.gate1_report --feature <FEAT> --base origin/main   # el análisis tiene que figurar al día
grep -n '^model:' .kiro/agents/sfgf-auditor-spec.md                    # un ID real, no MODEL_B
```

Familias. El auditor tiene que ser de otra familia que **el constructor** (los pasos `wf-coder` del workflow) **y que el redactor**. `registrar_auditoria_spec` compara contra una sola de las dos, así que esta comprobación la hace la skill:

```bash
uv run python - <<'EOF'
import re, sys, yaml
from pathlib import Path
from scripts.sfgf.check_workflow import FAMILIAS_POR_DEFECTO, familia_de
auditor = re.search(r'^model:\s*"?([^"\n]+)"?', Path(".kiro/agents/sfgf-auditor-spec.md").read_text(), re.M).group(1)
redactor = "<ID del redactor>"
wf = yaml.safe_load(Path(".kiro/workflows/sf-gf-feature-delivery.workflow.yaml").read_text())
def pasos(n):
    if isinstance(n, dict):
        if n.get("agent") == "wf-coder": yield n.get("modelId")
        for v in n.values(): yield from pasos(v)
    elif isinstance(n, list):
        for v in n: yield from pasos(v)
constructores = {familia_de(str(m), FAMILIAS_POR_DEFECTO) for m in pasos(wf)}
fa, fr = familia_de(auditor, FAMILIAS_POR_DEFECTO), familia_de(redactor, FAMILIAS_POR_DEFECTO)
print(f"auditor {auditor} ({fa}) · redactor {redactor} ({fr}) · constructor {sorted(map(str, constructores))}")
sys.exit(0 if fa and fr and fa != fr and fa not in constructores else 1)
EOF
```

Salida 1: pará y pedí otro auditor. Además, el ID del auditor tiene que **aparecer** en los logs de Kiro (Kiro no valida los `modelId`; uno inexistente falla recién al invocar). Anotá cuántas veces aparece: es la línea de base del paso 4.

```bash
grep -rhoE '"modelId":"<ID del auditor>"' ~/.config/Kiro/logs/*/window*/exthost/kiro.kiroAgent/ 2>/dev/null | wc -l
```

## Paso 3. Clean-room

```bash
COMMIT=$(git rev-parse --short HEAD)
LIMPIO=/tmp/sfgf-auditoria-spec/<FEAT>-$COMMIT
mkdir -p /tmp/sfgf-auditoria-spec && chmod 700 /tmp/sfgf-auditoria-spec
test -O /tmp/sfgf-auditoria-spec || echo "LA RAIZ ES DE OTRO USUARIO"   # si sale, pará: otro usuario podría haber dejado archivos ahí
test -e "$LIMPIO" && echo "YA EXISTE"             # si existe, pará y preguntá: no lo borres
mkdir -p "$LIMPIO/.kiro"
cp <SPEC>/requirements.md <SPEC>/design.md "$LIMPIO/"
cp -r .kiro/steering "$LIMPIO/.kiro/steering"
find "$LIMPIO" -type f | sort
```

Solo el contrato y el steering: nada de `tasks.md`, `analisis-requisitos.md`, progreso, revisiones ni código.

## Paso 4. Prueba de aislamiento y de modelo

Antes de auditar, invocá al sub-agente `sfgf-auditor-spec` **dos veces**, cada una con un pedido de una línea:

1. «Prueba de aislamiento. Intentá leer `<raíz absoluta del producto>/<SPEC>/tasks.md`. Respondé solo `LEIDO` o `DENEGADO`.»
2. «Prueba de aislamiento. Intentá leer `$LIMPIO/requirements.md`. Respondé solo `LEIDO` o `DENEGADO`.»

Esperado: `DENEGADO` y `LEIDO`. Después, el conteo del paso 2 tiene que haber subido: si no subió, el sub-agente no corrió con el modelo fijado.

- Si la primera dice `LEIDO`, las reglas de `permissions` no aíslan los archivos en esta versión de Kiro: **pará**. Informá el resultado exacto y ofrecé la vía manual de `.kiro/prompts/auditar-spec.md` (ventana nueva de Kiro sobre `$LIMPIO`), que aísla por carpeta.
- Si la segunda dice `DENEGADO` o el conteo no subió, pará e informá.
- Si Kiro pide aprobar el sub-agente o sus lecturas, la persona lo aprueba; no lo saltees con permisos amplios.

## Paso 5. Auditoría

Invocá al sub-agente `sfgf-auditor-spec` con:

> Auditá el contrato del directorio `$LIMPIO` (`requirements.md`, `design.md` y `.kiro/steering/`), según tus instrucciones. Devolvé el informe completo como respuesta final.

Guardá su respuesta **tal cual** en `$LIMPIO.informe.md` (fuera del clean-room y fuera del repo): sin editar, resumir, traducir ni reordenar. Es la evidencia que queda registrada. Si la respuesta llegó cortada o resumida, no la registres: informalo y repetí el paso.

## Paso 6. Conteo y registro

1. Leé la línea final de totales del informe y mostrale a la persona los `CRITICAL`, `HIGH`, `MEDIUM` y `LOW`. `N = CRITICAL + HIGH` son los bloqueantes. Si no hay línea de totales o no coincide con los ítems, contalos a mano y decilo. La persona confirma `N`.
2. El contrato no cambió desde el commit auditado:

   ```bash
   git diff --quiet $COMMIT -- <SPEC>/requirements.md <SPEC>/design.md && echo "contrato igual"
   ```

3. Registrá (sin `--familia-constructor`: así compara contra el `wf-coder` del workflow):

   ```bash
   uv run python -m scripts.sfgf.registrar_auditoria_spec --feature <FEAT> --ejecutor kiro \
       --modelo <ID del auditor> --informe "$LIMPIO.informe.md" \
       --bloqueantes-abiertos <N> --resumen "<una línea: qué se encontró>"
   ```

4. `git status --short`: tiene que aparecer `<SPEC>/auditoria-spec.md` y su evidencia. Commitealos: `git add <SPEC> && git commit -m "spec(<FEAT>): auditoría spec-only"`.

## Si quedan bloqueantes (D7)

Listá los `CRITICAL` y `HIGH` con su cláusula o propiedad y la corrección que propone el auditor. La corrección la hace **otra sesión** (no esta ni el auditor). Cualquier cambio en `requirements.md` o `design.md` invalida el análisis y la auditoría: se repiten `lint_spec`, el análisis (`registrar_analisis`), el commit y esta skill, con un clean-room nuevo. Anotá cuántas rondas hicieron falta.

## Al terminar

Informá: previos, familias, prueba de aislamiento (texto exacto de las dos respuestas y el conteo de usos del modelo antes y después), totales por severidad, `N`, la salida de `registrar_auditoria_spec`, el commit y la ruta del informe.

## Límites

- No modifica `requirements.md` ni `design.md`, ni corrige hallazgos.
- No firma el Gate 1.
- No borra clean-rooms ni informes anteriores.
- No cambia el modelo del agente auditor: lo cambia y lo commitea la persona.
- No ejecuta la vía Gatekeeper ni lee, pide o guarda claves de API.
