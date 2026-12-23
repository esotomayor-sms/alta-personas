---
name: sfgf-auditar-spec
description: Ejecuta la auditoría spec-only del Gate 1 de una Feature SF-GF por la vía Kiro - verifica los previos y que el auditor sea de otra familia que el constructor y el redactor, arma el clean-room, abre una ventana de Kiro sobre él con el prompt listo, y cuando la persona guarda el informe verifica el modelo, cuenta los bloqueantes y registra con registrar_auditoria_spec. Usar cuando el usuario pida auditar la spec, hacer la auditoría spec-only o el paso D6 de una Feature.
---

# SF-GF · Auditoría spec-only del Gate 1 (vía Kiro)

**Es opcional**: `sign_gate1` no la exige y sus hallazgos no bloquean la firma.

Automatiza la receta `.kiro/prompts/auditar-spec.md` (paso D6 de la guía 20) salvo lo que tiene que pasar en otra sesión: la persona elige el modelo del auditor, pega el prompt y guarda la respuesta. Todo lo demás lo hace esta skill.

Es la vía Kiro: no usa clave de API y el aislamiento lo declara quien registra (`docs/07` §1.7 de SF-GF). La vía Gatekeeper (`sfgf-gatekeeper run --mode spec-only`, `docs/07` §2.3) es equivalente para `sign_gate1` y tiene más garantías, pero consume la clave de Gemini; esta skill no la ejecuta.

**Por qué una ventana y no un sub-agente.** Se probó en un ciclo de prueba de SF-GF (Kiro IDE 1.7.2, workflows habilitados): un agente propio de `.kiro/agents/` invocado como sub-agente se lanza como corrida de workflow (`agent://…`) y **no respeta** su `model` (corrió con el de la sesión) ni sus `permissions` (leyó `tasks.md`, fuera del clean-room). La ventana abierta sobre el clean-room es la única forma de aislar los archivos. Si una versión nueva de Kiro cambia eso, se vuelve a probar antes de cambiar esta skill.

## Constantes

- Se ejecuta con Kiro abierto sobre **la raíz del producto**. Todos los comandos con `cwd` en esa raíz; no uses `cd`.
- `<FEAT>` es el ID (`FEAT-000`) y `<SPEC>` la carpeta (`.kiro/specs/FEAT-000-<slug>`).
- Raíz de los clean-rooms: `/tmp/sfgf-auditoria-spec/`. El prompt y el informe van **al lado** del clean-room (`$LIMPIO.prompt.md`, `$LIMPIO.informe.md`), no adentro: el auditor no los ve.
- Una verificación que falla se informa con el texto exacto y se para. No la repares editando `scripts/sfgf/`: se corrige en SF-GF.

## Paso 1. Parámetros

Pedí los que falten. No inventes ninguno.

| Parámetro | Regla |
| :--- | :--- |
| Feature | `<FEAT>`, con su carpeta en `.kiro/specs/` |
| Modelo que redactó el contrato | ID de `/model` del que escribió `requirements.md` y `design.md` |
| Modelo del auditor | ID de `/model`. Sugerí el del revisor B del workflow (ya es de otra familia que el constructor); la persona decide |

## Paso 2. Previos

```bash
git branch --show-current                         # spec/<FEAT>-<slug>
git status --porcelain -- <SPEC>                  # vacío: el contrato está commiteado
uv run python -m scripts.sfgf.lint_spec --feature <FEAT>                 # sin errores
uv run python -m scripts.sfgf.gate1_report --feature <FEAT> --base origin/main   # «Análisis de requisitos: al día»
```

Familias. El auditor tiene que ser de otra familia que **el constructor** (los pasos `wf-coder` del workflow) **y que el redactor**. `registrar_auditoria_spec` compara contra una sola de las dos, así que esta comprobación la hace la skill:

```bash
uv run python - <<'EOF'
import sys, yaml
from pathlib import Path
from scripts.sfgf.check_workflow import FAMILIAS_POR_DEFECTO, familia_de
auditor, redactor = "<ID del auditor>", "<ID del redactor>"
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

Salida 1: pará y pedí otro auditor. Además, el ID del auditor tiene que **aparecer** en los logs de Kiro (Kiro no valida los `modelId`). Anotá cuántas veces aparece: es la línea de base del paso 5.

```bash
grep -rhoE '"modelId":"<ID del auditor>"' ~/.config/Kiro/logs/*/window*/exthost/kiro.kiroAgent/ 2>/dev/null | wc -l
```

## Paso 2b. Qué ronda toca

```bash
uv run python -m scripts.sfgf.rondas_auditoria_spec estado --feature <FEAT>
```

Mostrale la recomendación a la persona. Si dice que no hace falta otra ronda o que se llegó al tope, **no sigas**: informalo y que decida ella. Si hay hallazgos abiertos, ayudala a decidir cada uno (Paso 6) antes de seguir. Con la **ronda 1** seguí el Paso 3 tal cual (ronda ciega y completa). Desde la **ronda 2** es de verificación: seguí el Paso 3 con las dos diferencias del Paso 3b.

## Paso 3. Clean-room y prompt

```bash
COMMIT=$(git rev-parse --short HEAD)
LIMPIO=/tmp/sfgf-auditoria-spec/<FEAT>-$COMMIT
mkdir -p /tmp/sfgf-auditoria-spec && chmod 700 /tmp/sfgf-auditoria-spec
test -O /tmp/sfgf-auditoria-spec || echo "LA RAIZ ES DE OTRO USUARIO"   # si sale, pará: otro usuario podría haber dejado archivos ahí
test -e "$LIMPIO" && echo "YA EXISTE"             # si existe, pará y preguntá: no lo borres
mkdir -p "$LIMPIO/.kiro"
cp <SPEC>/requirements.md <SPEC>/design.md "$LIMPIO/"
cp <SPEC>/checklist-transversal.md "$LIMPIO/" 2>/dev/null || cp .kiro/spec-templates/checklist-transversal.md "$LIMPIO/"
if [ -f <SPEC>/auditoria-xs-alcance.yaml ]; then
  cp <SPEC>/auditoria-xs-alcance.yaml "$LIMPIO/"
  sha256sum <SPEC>/auditoria-xs-alcance.yaml
fi
cp -r .kiro/steering "$LIMPIO/.kiro/steering"
sed -n '/^## Prompt para la sesión del auditor/,/^## Qué garantiza y qué no/{//!p}' .kiro/prompts/auditar-spec.md > "$LIMPIO.prompt.md"
find "$LIMPIO" -type f | sort; wc -l "$LIMPIO.prompt.md"
```

Solo el contrato, el checklist que `requirements.md` enlaza y el steering: nada de `tasks.md`, `analisis-requisitos.md`, progreso, revisiones ni código. El prompt no puede quedar vacío.

## Paso 3b. Solo en una ronda de verificación o de cierre

Con el clean-room armado (Paso 3), antes de abrir la ventana:

```bash
uv run python -m scripts.sfgf.rondas_auditoria_spec preparar --feature <FEAT> --destino "$LIMPIO"
sed -n '/^## Prompt de la ronda de verificación/,$p' .kiro/prompts/auditar-spec.md | tail -n +2 > "$LIMPIO.prompt.md"
```

Eso agrega `rondas-previas.md` al clean-room (lo decidido y lo que cambió) y reemplaza el prompt por el de la ronda de verificación. Es lo único que el auditor ve de las rondas anteriores.

**Ronda de cierre** (opcional, solo si `estado` la ofrece o la persona la pide): el historial completo y el diff acumulado desde la ronda 1, y el prompt de cierre. Sugerí un auditor distinto de los de las rondas anteriores.

```bash
uv run python -m scripts.sfgf.rondas_auditoria_spec preparar --feature <FEAT> --destino "$LIMPIO" --cierre
sed -n '/^## Prompt de la ronda de cierre/,/^## Prompt de la ronda de verificación/{//!p}' .kiro/prompts/auditar-spec.md > "$LIMPIO.prompt.md"
```

Es la última ronda. Al llevarla al registro, `kind: cierre` y `verdict` (`CERRADA` o `CON_RESERVAS`, el que dice la última línea del informe) y las reservas como hallazgos.

## Paso 4. La sesión del auditor (la hace la persona)

Abrí la ventana: `kiro -n "$LIMPIO"`. Después pedile a la persona, en este orden:

1. Confiar en el workspace de esa ventana.
2. Abrir una **sesión nueva** en modo chat (no Spec) y elegir el modelo del auditor en el selector.
3. Pegar el contenido de `$LIMPIO.prompt.md` (mostrale la ruta) y esperar el informe completo.
4. Guardar la respuesta **tal cual** en `$LIMPIO.informe.md` (mostrale la ruta completa y aclarale que va **al lado** de la carpeta del clean-room, no adentro), sin editarla.
5. Avisarte. Detenete hasta que avise.

## Paso 5. Verificar, contar y registrar

1. El informe existe, no está vacío y termina con la línea de totales. Si llegó cortado, no lo registres: informalo y repetí el paso 4. Si no está en `$LIMPIO.informe.md`, buscalo adentro del clean-room (la sesión del auditor puede haberlo guardado ahí) y movelo comprobando que el contenido no cambió:

   ```bash
   find "$LIMPIO" -name '*.informe.md'
   sha256sum "$LIMPIO/<archivo>"; mv -n "$LIMPIO/<archivo>" "$LIMPIO.informe.md"; sha256sum "$LIMPIO.informe.md"   # mismo hash
   ```
2. El modelo corrió: el conteo del paso 2 tiene que haber subido. Si no subió, pará e informá.
3. El contrato no cambió desde el commit auditado:

   ```bash
   git diff --quiet $COMMIT -- <SPEC>/requirements.md <SPEC>/design.md && echo "contrato igual"
   ```

4. Si el clean-room recibió `auditoria-xs-alcance.yaml`, el informe debe seguir el bloque
   `Formato obligatorio de informe XS` del prompt: declaración con SHA, Hallazgos, Deudas de
   plataforma y Resultado. `N` cuenta exclusivamente `CRITICAL` y `HIGH` de
   `CONTRADICCION_DIRECTA` que citen una decisión aprobada y dos pasajes incompatibles de
   `requirements.md`, reproducidos literalmente. Una observación `FUNCIONAL` o
   `PLATAFORMA` es recomendación o deuda: no la corrijas, no reabras el alcance y no la cuentes.
   El registrador verifica el SHA, los totales y esa regla. Sin manifiesto, leé los totales de la
   receta normal. La persona confirma el `N` calculado.
5. Registrá (sin `--familia-constructor`: así compara contra el `wf-coder` del workflow):

   ```bash
   uv run python -m scripts.sfgf.registrar_auditoria_spec --feature <FEAT> --ejecutor kiro \
       --modelo <ID del auditor> --informe "$LIMPIO.informe.md" \
       --bloqueantes-abiertos <N> --resumen "<una línea: ronda, totales y qué se encontró>"
   ```

6. Llevá la ronda al registro `<SPEC>/auditoria-spec-rondas.yaml` (si no existe, copiá `.kiro/spec-templates/auditoria-spec-rondas.template.yaml`): agregá la ronda con `contract_commit: $COMMIT` y un hallazgo por ítem del informe, todos `ABIERTO`. Después `uv run python -m scripts.sfgf.rondas_auditoria_spec validar --feature <FEAT>`.
7. Commiteá `auditoria-spec.md`, su evidencia y el registro: `git add <SPEC> && git commit -m "spec(<FEAT>): auditoría spec-only, ronda <k>"`.

## Si quedan bloqueantes (D7)

Los hallazgos no bloquean el Gate 1: la persona puede firmar sin corregirlos y sin correr otra ronda.
No abras una ronda nueva si no la pide.

**Decidí cada hallazgo y dejalo escrito.** Con la tabla de abajo, la persona resuelve cada uno y lo pasás en `auditoria-spec-rondas.yaml` a `CORREGIDO` (qué cambió, cuando ya se corrigió y commiteó), `ACEPTADO` o `FALSO_POSITIVO` (`reason` y `decided_by` con una persona real: no lo completes por ella). Un hallazgo decidido no se reabre en la ronda siguiente sin evidencia nueva; por eso hay que decidirlos todos antes de otra ronda.

Para una Feature XS, solo se eleva una `CONTRADICCION_DIRECTA` registrada como bloqueante. Mostrá al
Spec Architect los dos pasajes incompatibles reproducidos literalmente desde `requirements.md`,
la decisión aprobada y las cláusulas citadas. El auditor no decide la corrección ni abre un Change
Request: el Spec Architect decide si corresponde abrirlo.
Las recomendaciones `FUNCIONAL` y las deudas `PLATAFORMA` quedan en la evidencia y no invalidan una
auditoría sin contradicciones directas. Un hallazgo que viene de algo que el clean-room no tenía es
un defecto de esta skill: informalo. Para otras tallas, cualquier corrección la hace **otra sesión**
que la del auditor. Un cambio de contrato deja desactualizada la auditoría registrada; un cambio en `requirements.md`
exige además repetir el análisis. Cada ronda usa un clean-room y una sesión nuevos.

## Al terminar

Informá: previos, familias, conteo de usos del modelo antes y después, totales por severidad, `N`, la salida de `registrar_auditoria_spec`, el commit y las rutas del clean-room y del informe.

## Límites

- No modifica `requirements.md` ni `design.md`, ni corrige hallazgos.
- No firma el Gate 1.
- No borra clean-rooms ni informes anteriores.
- No audita desde esta sesión ni con un sub-agente (ver «Por qué una ventana»).
- No ejecuta la vía Gatekeeper ni lee, pide o guarda claves de API.
