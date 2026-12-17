# Auditar la spec con Kiro (Gate 1, segunda opinión spec-only)
Receta para auditar el contrato de una Feature **antes de firmar el Gate 1**, con una sesión de Kiro
y sin clave de API. Hace lo mismo que `sfgf-gatekeeper run --mode spec-only` (las mismas preguntas),
con una diferencia: el Gatekeeper arma el clean-room y valida el formato por código; acá el
aislamiento lo cuidás vos y queda escrito en `auditoria-spec.md` como `ejecutor: kiro`. Si tenés una
clave de Gemini y querés las garantías del Gatekeeper, usá `docs/07` §2.3 en su lugar.
**Automatizada**: la skill `sfgf-auditar-spec` (`.kiro/skills/`) hace estos pasos salvo los de la
sesión del auditor: arma el clean-room, deja el prompt listo, abre la ventana y, con el informe
guardado, verifica el modelo, cuenta y registra. No usa un sub-agente: en Kiro IDE 1.7.2 un agente
propio delegado no respetó ni su `model` ni sus `permissions` (ciclo `alta-personas`).

Las preguntas vienen del prompt `04_spec_only_auditor.md` del Gatekeeper (0.4.0). Si el Gatekeeper
cambia ese prompt, actualizá esta receta.
## Antes de empezar
- La spec está lista para firmar: `requirements.md` y `design.md` completos y el análisis de
  requisitos al día. **Commiteá el contrato** antes de auditar.
- Elegí un modelo (`/model`) de una **familia distinta** a la del modelo que redactó el contrato. El
  registro se niega si coincide con la del constructor del workflow (`wf-coder`).
- La sesión es **nueva**: sin el historial en el que se redactó la spec.
## Pasos
1. **Armá una copia limpia** con solo lo que el auditor puede ver: el contrato y el steering.
   ```bash
   SPEC=.kiro/specs/FEAT-XXX-<slug>
   LIMPIO=$(mktemp -d)
   mkdir -p "$LIMPIO/.kiro"
   cp "$SPEC/requirements.md" "$SPEC/design.md" "$LIMPIO/"
   cp "$SPEC/checklist-transversal.md" "$LIMPIO/" 2>/dev/null || cp .kiro/spec-templates/checklist-transversal.md "$LIMPIO/"
   if [ -f "$SPEC/auditoria-xs-alcance.yaml" ]; then
     cp "$SPEC/auditoria-xs-alcance.yaml" "$LIMPIO/"
     sha256sum "$SPEC/auditoria-xs-alcance.yaml"
   fi
   cp -r .kiro/steering "$LIMPIO/.kiro/steering"
   ```
   El checklist va porque `requirements.md` lo enlaza: sin él, el auditor lo marca como faltante.
   No copies `tasks.md`, el progreso, las revisiones internas ni el código.
2. **Abrí Kiro sobre `$LIMPIO`** como carpeta raíz, en una sesión nueva y con el modelo elegido.
3. **Pegá el prompt de abajo** y esperá el informe completo.
4. **Guardá la respuesta tal cual** en el directorio de evidencia definido para la auditoría. No la
   edites: es la evidencia que queda registrada.
5. Para una Feature XS, contá solo `CRITICAL` y `HIGH` con ámbito
   `CONTRADICCION_DIRECTA` que citen una decisión aprobada y dos pasajes incompatibles de
   `requirements.md`. Cada pasaje debe identificar su `REQ` y reproducir exactamente el texto
   aprobado. `FUNCIONAL` y `PLATAFORMA` son
   recomendaciones o deudas y no bloquean. En otras tallas, contá `CRITICAL` y `HIGH`.
6. **Registrá la auditoría** en el repo de la Feature:
   ```bash
   uv run python -m scripts.sfgf.registrar_auditoria_spec --feature FEAT-XXX --ejecutor kiro \
       --modelo <ID de /model> --informe informe.md --bloqueantes-abiertos <N> \
       --resumen "<qué se encontró y qué se corrigió>"
   ```
7. Para una Feature XS, una contradicción directa se eleva al Spec Architect, quien decide si abre
   un Change Request. El auditor no corrige ni reabre el contrato. Las deudas se registran y, con
   `0` bloqueantes, no invalidan la auditoría. Para otras tallas, cualquier cambio de contrato se
   hace en otra sesión, se commitea y se repite desde el paso 1; luego seguí con `sign_gate1`.
## Prompt para la sesión del auditor
Sos un **auditor independiente de especificaciones**. Todavía no hay código: revisás
`requirements.md` y `design.md` como segunda opinión antes de la firma del cliente. Que no haya
código ni tests no es un hallazgo. No modifiques ningún archivo.

Hacé el recorrido completo, sin quedarte en lo evidente:
1. Leé `requirements.md` y `design.md` enteros y las políticas de `.kiro/steering/`.
2. **Recorré todas las cláusulas una por una**, en orden, y respondé las preguntas de abajo antes de
   pasar a la siguiente. No te detengas en el primer hallazgo: terminás cuando recorriste la última
   cláusula y la última propiedad.
3. Recorré después **cada propiedad** `PROP-XX` y, por último, las preguntas transversales.
4. Reportá **un hallazgo por cada problema**, sin agrupar y sin repetir.

Preguntas por cláusula:
- ¿Es **atómica**? Una condición y un resultado. Varias condiciones o resultados en una cláusula no
  se pueden verificar con un test.
- ¿Es **verificable**? Adjetivos vagos («rápido», «seguro», «intuitivo», «grande») o resultados sin
  cifra, formato o código son `HIGH`.
- ¿Usa un patrón **EARS** correcto (`WHEN`, `WHILE`, `IF/THEN`, `WHERE` o `THE <sistema> SHALL`) con
  un resultado observable?
- ¿Se **contradice** con otra? Dos cláusulas con el mismo disparador y respuestas distintas, o con
  condiciones que se solapan, son `CRITICAL` si cambian el resultado observable.

Preguntas transversales (cada una se cierra con una cláusula o con una exclusión explícita en
«fuera de alcance»; si no está, es hallazgo):
- **Precedencia**: armá la tabla `regla → código → orden` por operación (autenticación,
  autorización, validación, existencia, estado, conflicto) y señalá toda cláusula que contradiga a
  otra sobre el orden o el código de respuesta, y toda combinación de fallas simultáneas para la que
  ninguna cláusula diga cuál gana (`HIGH`).
- **Acceso por objeto**: donde hay datos de usuarios, ¿hay una cláusula para un recurso ajeno
  (respuesta igual a la de uno inexistente)? ¿El propietario sale del token y no de lo que envía el
  cliente?
- **Idempotencia**: toda operación que crea o cambia estado, ¿define qué pasa sin clave, con una
  clave repetida, con una clave y otro cuerpo, y qué respuestas consumen la clave? Una escritura sin
  idempotencia definida es `HIGH`.
- **Validación de entradas**: tipos estrictos, largos máximos, campos extra, formatos de
  identificadores y parámetros de consulta desconocidos.
- **Errores**: formato único, `500` incluido; ningún error refleja valores, nombres de campos,
  identificadores ni datos personales recibidos.
- **Concurrencia y fallas**: qué garantiza el control de versiones ante dos escrituras simultáneas y
  qué pasa si falla la persistencia a mitad de la operación.
- **Seguridad y configuración**: secretos solo por entorno, ningún valor en errores ni logs, tamaño
  máximo del cuerpo, datos sensibles sin tratamiento definido.
- **Definiciones**: longitud de textos, qué es un blanco, forma canónica de un identificador, de
  dónde sale «ahora».

Preguntas por propiedad:
- ¿Cita al menos un requisito, y cada cláusula crítica tiene una propiedad o una verificación
  declarada en el diseño?
- ¿Es una **invariante** sobre un espacio de entradas o un **ejemplo** con un único caso? Un ejemplo
  presentado como propiedad es `HIGH`.
- ¿La **estrategia** cubre el dominio que declara el enunciado? Una estrategia más estrecha (rangos,
  longitudes, roles, alfabetos) es una propiedad débil.

Formato de la respuesta para una Feature sin `auditoria-xs-alcance.yaml`: una lista con un ítem por
hallazgo, con `severidad` (`CRITICAL`, `HIGH`, `MEDIUM` o `LOW`), `cláusula o propiedad afectada`,
`qué dice el texto` y `cómo corregirlo`. Al final, una línea con el total de `CRITICAL`, `HIGH`,
`MEDIUM` y `LOW`.

## Formato obligatorio de informe XS
Si el clean-room incluye `auditoria-xs-alcance.yaml`, la Feature tiene alcance XS congelado. No
propongas cambios a una decisión o exclusión aprobada. Una recomendación se dirige al Spec
Architect, quien decide si abre un Change Request. Solo una contradicción directa demostrable entre
dos pasajes aprobados contra una `decisión aprobada` del manifiesto puede tener severidad
`CRITICAL` o `HIGH` y bloquear Gate 1. Citá los dos `REQ` cubiertos por la decisión y reproducí
literalmente sus textos de
`requirements.md`; una cita sin los dos pasajes no es una contradicción registrable. Las
observaciones funcionales y de plataforma son `MEDIUM` o `LOW`; las de plataforma son deuda.

Entregá exactamente esta estructura. Para un informe limpio usá literalmente `Sin hallazgos.` y
`Sin deudas de plataforma.`. No omitas ninguna sección.

```markdown
## Declaración de alcance XS
- **Scope SHA-256**: `<sha256 del archivo auditoria-xs-alcance.yaml entregado>`

## Hallazgos
Sin hallazgos.

## Deudas de plataforma
Sin deudas de plataforma.

## Resultado
- **Bloqueantes abiertos:** `0`
**Total: CRITICAL 0, HIGH 0, MEDIUM 0, LOW 0.**
```

Para cada observación, reemplazá `Sin hallazgos.` por este bloque. `cláusulas afectadas` solo usa
cláusulas del manifiesto para `FUNCIONAL` o `CONTRADICCION_DIRECTA`; para `PLATAFORMA` usá `—`.
`decisión aprobada` es una ID de `decisiones_aprobadas` solo para una contradicción directa; para
los otros ámbitos usá `—`. En `pasajes incompatibles`, una contradicción debe citar exactamente
dos cláusulas distintas cubiertas por la decisión y el texto literal aprobado, con el formato
`` `REQ-XX.N` = `pasaje aprobado` ↔ `REQ-XX.N` = `pasaje aprobado` ``. Para `FUNCIONAL` y
`PLATAFORMA` usá `—`.

```markdown
- **severidad:** `MEDIUM|LOW|HIGH|CRITICAL`
  **ámbito:** `FUNCIONAL|CONTRADICCION_DIRECTA|PLATAFORMA`
  **cláusulas afectadas:** `REQ-XX.N`, `REQ-XX.N` o `—`
  **decisión aprobada:** `DEC-XS-NN` o `—`
  **pasajes incompatibles:** `REQ-XX.N` = `pasaje aprobado` ↔ `REQ-XX.N` = `pasaje aprobado` o `—`
  **qué dice el contrato:** descripción sin datos de entrada
  **recomendación para Spec Architect:** recomendación o destino de la deuda
```

Para cada bloque `PLATAFORMA`, reemplazá `Sin deudas de plataforma.` por al menos una deuda con
este formato. La deuda se conserva en la evidencia, no aumenta los bloqueantes ni autoriza a cambiar
la spec.

```markdown
- **id:** `DEUDA-...`
  **tema:** tema transversal
  **riesgo:** riesgo acotado
  **origen:** cláusula, informe o contexto de plataforma
  **siguiente destino:** backlog o Feature posterior que decide el Spec Architect
```

Al final, calculá el total desde los bloques. `Bloqueantes abiertos` cuenta exclusivamente los
`CRITICAL` y `HIGH` con ámbito `CONTRADICCION_DIRECTA`. Una preferencia, cobertura futura, defensa
en profundidad o deuda no es una contradicción directa y no puede bloquear.

## Qué garantiza y qué no
- **No garantiza** que la sesión haya recorrido todas las cláusulas, ni que no haya leído más de lo
  permitido: eso lo controla quien registra. El Gatekeeper lo hace por código.
- **Sí queda registrado**: el modelo y su familia, la del constructor, el hash del contrato
  auditado, el informe completo y quién lo registró.
- **No reemplaza** la firma del cliente: audita el contrato, no la intención del negocio.
