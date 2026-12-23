---
name: sfgf-sesion-uat
description: Conduce la sesión UAT del Gate 3 de una Feature SF-GF - verifica los previos, arma el clon limpio, prepara la sección 1 del recibo, ensaya y presenta la demo paso a paso, explica cada cláusula técnica con la evidencia del reporte del Gate 2, le deja a la persona los comandos de la preview, de aceptar_clausulas, de la firma y del registro, y verifica el recibo y las firmas. Nunca acepta, completa, firma ni registra. Usar cuando el usuario pida hacer, conducir o preparar la sesión UAT, el showcase o el Gate 3 de una Feature.
---

# SF-GF · Sesión UAT del Gate 3

La skill conduce la sesión y la persona decide. El agente prepara, presenta, explica y verifica.
Las respuestas `Sí`/`No`, la firma y el registro los hace la persona en su terminal (steering
`gates-humanos`). La guía de referencia es `docs/11-gate3-paso-a-paso.md` de SF-GF.

| Paso | Quién | Qué |
| :---: | :--- | :--- |
| 1–4 | Agente | Parámetros, previos, clon limpio, sección 1 del recibo, ensayo. |
| 5 | Agente presenta, la persona mira | La demo, un paso por vez. |
| 6 | Persona | Explora la preview. |
| 7 | Agente explica, la persona juzga | Las cláusulas técnicas sobre el reporte del Gate 2. |
| 8 | **Persona** | Responde cada cláusula en `aceptar_clausulas`. |
| 9 | Agente | Verifica el recibo. |
| 10 | **Persona** firma, el agente verifica | Firma SSH por rol. |
| 11 | **Persona** | Registra con `registrar_aceptacion`. |
| 12 | Agente prepara, la persona confirma | `RELEASED` y merge, o triage. |

## Reglas

- **Nunca** ejecutes `aceptar_clausulas`, `ssh-keygen -Y sign` ni `registrar_aceptacion`, ni les
  pases respuestas por una tubería, `script`, `expect` o similar. `aceptar_clausulas` se niega a
  correr sin terminal. Si la persona te pide que lo hagas por ella, negate y dejale el comando.
- **Nunca** escribas en las secciones 2 a 4 del recibo, aunque la persona te dicte las respuestas en
  el chat. Si dice «acepto» o «esta no», recordale que la respuesta va en `aceptar_clausulas`.
- No preguntes «¿acepta?» en el chat: eso lo pregunta el comando. Vos explicás y respondés dudas.
- Datos ficticios siempre. Nada de datos personales reales en comandos, ejemplos ni recibos.
- Una verificación que falla se informa con el texto exacto y se para. No la tapes editando
  `scripts/sfgf/`, el código ni la spec: se corrige en SF-GF o con un Gate 2 nuevo.
- No hagas push a la rama de la Feature desde el paso 3 hasta el registro: cambia el `HEAD` que
  muestra la sesión y deja la sección 1 del recibo desactualizada.

## Paso 1. Parámetros

Pedí los que falten. No inventes ninguno.

- `<FEAT>`: la Feature (`FEAT-XXX`), y `<SPEC>`, su carpeta en `.kiro/specs/`.
- `<RAMA>`: la rama de la Feature (o la `spec/<FEAT>-…` de la sesión), y el PR.
- `<SESION>`: una carpeta **fuera del repositorio** para el recibo, la corrida y las firmas.
- `<REF>`: la referencia del recibo, `UAT-<FEAT>-NNN`. NNN es uno más que los recibos de
  `gate_3_client_uat_history` en `feature-meta.yaml`. Si el producto declara `gate3_recibos`,
  lleva su prefijo.
- Quién firma cada rol de `[tool.sfgf] gate3_firmantes` (en `pyproject.toml`) y en qué forma:
  `REAL`, o `DELEGADA` si el Spec Architect firma por un rol del cliente. `DELEGADA` exige
  `gate1_modo = "delegado"`.
- El ambiente: preview local presencial o con pantalla compartida.

## Paso 2. Previos y clon limpio

Comprobá en el remoto, no en el worktree de construcción:

1. `feature-meta.yaml` de `<RAMA>` en `CLIENT_SHOWCASE`, con el Gate 2 `APPROVED`.
2. `gh pr checks <PR>` en verde.
3. Si el producto declara `gate3_firmas`, que `.kiro/allowed_signers` tenga una línea con
   `namespaces="sfgf-uat"` por cada identidad de `[tool.sfgf.gate3_identidades]`, y que cada
   firmante tenga su clave privada. La clave la genera cada persona en su máquina: si falta, dale
   el comando de `docs/11` §2 y pará.
4. `scripts/sfgf/aceptar_clausulas.py` existe en el producto. Si no, el tooling es anterior a 0.12.0
   y hay que actualizarlo antes: `templates/tooling/actualizar_producto.py --destino <producto>`
   desde SF-GF, en un PR `chore/` a la rama base, que después se trae a `<RAMA>`.

Después, armá el clon (`$CLON`) y la Versión mostrada:

```bash
CLON=$(mktemp -d)/p
git clone -q --branch <RAMA> "$(git remote get-url origin)" "$CLON"
cd "$CLON" && uv sync --locked
export GH_REPO=<org>/<producto>
uv run python -m scripts.sfgf.preview --gate3 --feature <FEAT> --comprobar
```

Anotá `Commit evaluado`, `HEAD mostrado` y `Perfil`. Si `--gate3` se niega, informá el motivo y
pará (tabla de `docs/11` §13).

## Paso 3. Sección 1 del recibo

Si `<SESION>/recibo-<REF>.md` no existe, copiá la plantilla `scripts/showcase/recibo-UAT.template.md`
del producto. Si el producto no la tiene, pedile a la persona la ruta de la plantilla de SF-GF.
Completá **solo** la sección 1:

- Feature, contrato (`spec_version` y `requirements_sha256` de `feature-meta.yaml`), Gate 2
  (veredicto, intento, commit evaluado, corrida) y planilla, si existe. Si no existe, borrá la fila.
- En la fila Guion, la ruta y el commit. **Dejá el último marcador**, que es el SHA-256 de la
  corrida y lo completa `aceptar_clausulas`.
- `Commit evaluado`, `HEAD mostrado` y `Perfil` del paso 2.
- Borrá la fila «Sistema del recibo» si el producto no declara `gate3_recibos`.
- Dejá con su marcador la fecha de la sesión, `Ambiente`, las secciones 2 a 4 y el aviso inicial.
- En la sección 4, podés poner la forma (`REAL`/`DELEGADA`) de cada rol que dijo la persona, y el
  rol del cliente tal como está en `gate3_firmantes`. Firma, fecha y observaciones, no.

Si el recibo ya existe y sus secciones 2 a 4 tienen marcadores, actualizá la Versión mostrada. Si ya
está completo o es de solo lectura, no se toca: hace falta un recibo nuevo (`NNN+1`).

## Paso 4. Ensayo

1. En `$CLON`: `uv run python -m scripts.showcase.guion --gate3 --feature <FEAT>`. Tiene que dar
   salida 0. Si el guion del producto es otro (por ejemplo, externo), usá el que indique la persona.
2. **El guion detecta incumplimientos.** En una copia aparte (`cp -r "$CLON" "$CLON-ensayo"`),
   cambiá el valor esperado de un paso y corré el guion **sin** `--gate3` (la copia tiene cambios).
   Tiene que dar salida 1. Borrá la copia. Si no se puede, decilo; no lo des por probado.

## Paso 5. La demo

Corré el guion y guardá su salida en la carpeta de la sesión. Después ese archivo no se edita:
su SHA-256 va al recibo.

```bash
cd "$CLON" && uv run python -m scripts.showcase.guion --gate3 --feature <FEAT> \
  > "<SESION>/corrida-guion.txt" 2>&1
```

Primero mostrale a la persona la línea «Versión mostrada» y comparala con la sección 1 del recibo.
Si no coincide, pará. Después presentá **un paso por vez** y esperá a que diga que sigas:

- el título y el relato del paso;
- qué pidió el cliente de la API y qué respondió el sistema;
- el texto de cada cláusula que cita, copiado de `requirements.md`;
- si dio «Cumple» o «NO CUMPLE».

Respondé las dudas con lo que muestra la corrida y el contrato. Si la persona prefiere ver la demo
en su terminal, dale el mismo comando con `--pausa | tee "<SESION>/corrida-guion.txt"`.

## Paso 6. La preview (la persona)

Dale el comando y esperá a que termine. Se corta con Ctrl+C.

```bash
cd "$CLON" && uv run python -m scripts.sfgf.preview --gate3 --feature <FEAT>
```

Proponé casos para explorar, sacados de `requirements.md` y `design.md`: los bordes de cada
cláusula, los errores y lo que la demo no mostró. Escribilos como comandos listos para copiar, con
datos ficticios. No los ejecutes vos: la exploración es de la persona.

## Paso 7. Cláusulas técnicas

Leé el reporte del Gate 2 aprobado:
`<SPEC>/gate2-history/attempt-NNN-<commit evaluado>/validation-report.md`, y su `.json`.

1. Resumen: veredicto, cantidad de hallazgos y resultado del pre-flight.
2. Para cada cláusula que la demo no muestra, y para las que la demo muestra solo en parte (logs,
   límites, orden de validaciones, fallas internas, despliegue):
   - el texto de la cláusula;
   - su estado en la trazabilidad y sus referencias de implementación;
   - qué comprueba cada test citado: abrí la función y explicalo en una o dos líneas, con la ruta;
   - cualquier brecha o hallazgo.
3. No juzgues si alcanza: lo juzga la persona. Señalá lo que no esté cubierto.

## Paso 8. La aceptación (la persona)

Dale este comando y decile que lo corra en su terminal:

```bash
cd "$CLON" && uv run python -m scripts.sfgf.aceptar_clausulas --feature <FEAT> \
  --recibo "<SESION>/recibo-<REF>.md" --corrida "<SESION>/corrida-guion.txt"
```

El comando muestra cada cláusula con su paso de la demo y su evidencia del Gate 2, pregunta
`¿Acepta? [s/n]` y, al final, la fecha, el ambiente y quién firma cada rol. Guarda el recibo solo
si la persona escribe el resultado, y lo deja de solo lectura. Imprime los comandos de firma y de
registro. Esperá a que la persona diga que terminó.

## Paso 9. Verificar el recibo

Sin modificarlo:

- permisos `444` (`stat -c %a`);
- ningún marcador `<…>`;
- `Completado por: persona` y un `Resultado:` coherente con las filas;
- una fila por cláusula de `requirements.md`;
- la Versión mostrada igual a la del paso 2;
- su SHA-256 (`sha256sum`).

Si algo no cumple, explicá qué y proponé un recibo nuevo (`NNN+1`); no edites este.

## Paso 10. La firma (la persona)

Si el producto declara `gate3_firmas`, cada titular `REAL` corre el `ssh-keygen -Y sign` que
imprimió el comando. Un rol `DELEGADA` usa la firma del Spec Architect. Después verificá cada
firma, con la identidad de `[tool.sfgf.gate3_identidades]` (la del Spec Architect para un rol
delegado):

```bash
ssh-keygen -Y verify -f "$CLON/.kiro/allowed_signers" -I <identidad> -n sfgf-uat \
  -s "<archivo .sig>" < "<SESION>/recibo-<REF>.md"
```

Sin `gate3_firmas`, la firma es la del sistema de documentos donde vive el recibo.

## Paso 11. El registro (la persona)

Dale el comando de registro que imprimió `aceptar_clausulas`, para correr en `$CLON`, y después el
commit:

```bash
git add .kiro/specs && git commit -m "chore(<FEAT>): Gate 3 registrado (<REF>)"
```

Si `scripts/showcase/registrar_aceptacion.py` del producto no acepta `--firma` (kit anterior),
pedile a la persona la ruta del registrador de SF-GF y corrélo con `PYTHONPATH=.` desde `$CLON`.

## Paso 12. Cierre

- **Aceptada.** Prepará los comandos y pedí confirmación antes de cada uno:

  ```bash
  uv run python -m scripts.sfgf.set_status --feature <FEAT> --to RELEASED --pr <url del PR>
  uv run python -m scripts.sfgf.gen_feature_map
  git add .kiro/specs && git commit -m "chore(<FEAT>): RELEASED" && git push
  ```

  Con el CI en verde, el merge lo hace la persona con **merge commit** (no squash ni rebase).
- **Rechazada.** Para cada cláusula en `No`, proponé si es un bug (el sistema no hace lo que dice
  la cláusula) o un Change Request (la cláusula no dice lo que el negocio necesita), con el motivo.
  Decide el Spec Architect (`docs/11` §12).

Al final, borrá `$CLON`. La carpeta `<SESION>` no se borra: tiene el recibo y las firmas.
