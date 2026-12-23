# Auditar la spec con Kiro (Gate 1, segunda opinión spec-only)

**Es opcional**: `sign_gate1` no la exige. Sirve de segunda opinión; quien firma decide qué corregir y
cuándo cortar las rondas.

Receta para auditar el contrato de una Feature **antes de firmar el Gate 1**, con una sesión de Kiro
y sin clave de API. Hace lo mismo que `sfgf-gatekeeper run --mode spec-only` (las mismas preguntas),
con una diferencia: el Gatekeeper arma el clean-room y valida el formato por código; acá el
aislamiento lo cuidás vos y queda escrito en `auditoria-spec.md` como `ejecutor: kiro`. Si tenés una
clave de Gemini y querés las garantías del Gatekeeper, usá `docs/07` §2.3 en su lugar.
**Automatizada**: la skill `sfgf-auditar-spec` (`.kiro/skills/`) hace estos pasos salvo los de la
sesión del auditor: arma el clean-room, deja el prompt listo, abre la ventana y, con el informe
guardado, verifica el modelo, cuenta y registra. No usa un sub-agente: en Kiro IDE 1.7.2 un agente
propio delegado no respetó ni su `model` ni sus `permissions` (verificado en un ciclo de prueba
de SF-GF; el detalle está en el CHANGELOG del tooling).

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
5. **Contá los hallazgos bloqueantes.** Para una Feature XS, solo `CRITICAL` y `HIGH` con ámbito
   `CONTRADICCION_DIRECTA` que citen una decisión aprobada y dos pasajes incompatibles de
   `requirements.md` (cada pasaje identifica su `REQ` y reproduce exactamente el texto aprobado);
   `FUNCIONAL` y `PLATAFORMA` son recomendaciones o deudas. En otras tallas, `CRITICAL` y `HIGH`.
   Dejan la auditoría sin quedar en verde, pero no impiden firmar.
6. **Registrá la auditoría** en el repo de la Feature:
   ```bash
   uv run python -m scripts.sfgf.registrar_auditoria_spec --feature FEAT-XXX --ejecutor kiro \
       --modelo <ID de /model> --informe informe.md --bloqueantes-abiertos <N> \
       --resumen "<qué se encontró y qué se corrigió>"
   ```
7. **Decidí qué corregir.** No hace falta llegar a `0` para firmar. En una Feature XS, una
   contradicción directa se eleva al Spec Architect, quien decide si abre un Change Request: el
   auditor no corrige ni reabre el contrato. En otras tallas, si corregís algo, hacelo en otra
   sesión (no la del auditor) y commiteá: un cambio en `requirements.md` obliga a repetir el análisis
   de requisitos (`registrar_analisis`). Otra ronda de auditoría es opcional y usa una **sesión
   nueva** desde el paso 1. Después seguí con `sign_gate1`. Anotá cada hallazgo y qué se decidió
   en el registro de rondas (ver «Rondas»).

## Rondas
Una auditoría que vuelve a recorrer todo el contrato en cada ronda, en una sesión sin memoria,
repite hallazgos y no converge. Para evitarlo:
- **Ronda 1: ciega y completa.** Es la que usa el prompt de abajo. Conserva la independencia.
- **Después de cada ronda, el registro.** Pasá cada hallazgo a `auditoria-spec-rondas.yaml` (plantilla:
  `.kiro/spec-templates/auditoria-spec-rondas.template.yaml`) y decidí uno por uno: `CORREGIDO`
  (qué cambió), `ACEPTADO` o `FALSO_POSITIVO` (por qué, y quién decidió). `ABIERTO` no se admite
  al preparar otra ronda.
- **Desde la ronda 2: verificación.** `python -m scripts.sfgf.rondas_auditoria_spec estado` dice qué
  sigue; `preparar` deja `rondas-previas.md` en el clean-room (lo decidido y las cláusulas y
  propiedades que cambiaron desde la ronda anterior) y se usa el prompt «de la ronda de
  verificación», al final de esta receta. Esa ronda comprueba las correcciones y audita solo lo
  que cambió: no vuelve a levantar lo aceptado ni lo descartado.
- **Ronda de cierre (opcional).** Después de las rondas de verificación, `preparar` con `cierre` deja
  en el clean-room el historial completo y el diff acumulado desde la ronda 1, y se usa el prompt «de
  la ronda de cierre». Comprueba que las correcciones siguen vigentes y que los cambios de rondas
  distintas no chocan, y da un veredicto: `CERRADA` o `CON_RESERVAS`. Conviene un modelo distinto de
  los que auditaron antes. Es la última ronda: no se hace otra después.
- **Cuándo parar.** Cuando una ronda no deja `CRITICAL` ni `HIGH` válidos, o a las 3 rondas. Nada de
  esto bloquea `sign_gate1`.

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

Criterio de severidad (aplicalo antes de poner `CRITICAL` o `HIGH`). Solo van con esas severidades:
1. una contradicción que cambia el resultado observable;
2. un comportamiento observable que el contrato no define o no deja verificable, donde debería
   (los casos marcados `HIGH` arriba);
3. una falla de seguridad o de integridad de datos **concreta**, con el escenario que la produce.
Todo lo demás es `MEDIUM` o `LOW`: higiene y redacción, preferencias, defensa en profundidad,
cobertura futura, mejoras. Ante la duda entre `HIGH` y `MEDIUM`, poné `MEDIUM` y describí el
escenario que justificaría subirlo.

Formato de la respuesta para una Feature sin `auditoria-xs-alcance.yaml`: una lista con un ítem por
hallazgo, con `severidad` (`CRITICAL`, `HIGH`, `MEDIUM` o `LOW`), `cláusula o propiedad afectada`,
`qué dice el texto` y `cómo corregirlo`. Al final, una línea con el total de `CRITICAL`, `HIGH`,
`MEDIUM` y `LOW`.

## Formato obligatorio de informe XS
Si el clean-room incluye `auditoria-xs-alcance.yaml`, la Feature tiene alcance XS congelado. No
propongas cambios a una decisión o exclusión aprobada. Una recomendación se dirige al Spec
Architect, quien decide si abre un Change Request. Solo una contradicción directa demostrable entre
dos pasajes aprobados contra una `decisión aprobada` del manifiesto puede tener severidad
`CRITICAL` o `HIGH` y contar como bloqueante. Citá los dos `REQ` cubiertos por la decisión y reproducí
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

## Prompt de la ronda de cierre
Sos un **auditor independiente de especificaciones** en la **ronda de cierre**: el contrato pasó por
varias rondas de auditoría y de corrección, y vos das el veredicto final. Todavía no hay código. No
modifiques ningún archivo. En el clean-room tenés `rondas-previas.md` con el historial completo (todas
las rondas y lo que se decidió con cada hallazgo) y el diff acumulado desde la ronda 1. **No es una
auditoría completa.**

1. Leé `rondas-previas.md`, `requirements.md`, `design.md` y las políticas de `.kiro/steering/`.
2. **Correcciones vigentes**: para cada hallazgo `CORREGIDO` de **cualquier** ronda, comprobá que el
   texto actual todavía lo resuelve y que un cambio posterior no lo deshizo ni lo contradijo.
3. **Aceptados y falsos positivos**: no los reportes. Solo si un cambio posterior los contradice o
   cambia su supuesto, y entonces citá ese cambio.
4. **Coherencia del conjunto**: con el diff acumulado, buscá choques entre cambios hechos en rondas
   distintas (contradicciones, precedencia, idempotencia, errores, propiedades que ya no cubren
   su cláusula). El foco es lo que cambió y lo que lo cita o es citado por eso.
5. No recorras el resto del contrato ni abras temas nuevos fuera de lo que cambió.
6. Aplicá el **mismo criterio de severidad** de la ronda ciega. Cada reserva es un hallazgo; solo los
   `CRITICAL` y `HIGH` válidos hacen que el veredicto sea `CON_RESERVAS`.

Formato de la respuesta: el de la ronda ciega, incluido el formato obligatorio de informe XS si el
clean-room trae `auditoria-xs-alcance.yaml`. Antes de la línea de totales, agregá
`Verificados: <N> de <M> corregidos.` y, como última línea, `Veredicto: CERRADA` (ningún `CRITICAL`
ni `HIGH`) o `Veredicto: CON_RESERVAS` (al menos uno).

## Prompt de la ronda de verificación
Sos un **auditor independiente de especificaciones** en una **ronda de verificación**: el contrato ya
se auditó y se corrigió. Todavía no hay código. No modifiques ningún archivo. En el clean-room tenés
`rondas-previas.md` con lo que se decidió antes y lo que cambió. **No es una auditoría completa**:
lo que no cambió ya se auditó.

1. Leé `rondas-previas.md`, `requirements.md`, `design.md` y las políticas de `.kiro/steering/`.
2. **Corregidos**: para cada uno, comprobá en el texto actual que la corrección existe, resuelve el
   problema y no introduce una contradicción. Si no, reportalo como hallazgo con origen
   `REABIERTO R<ronda>-<NN>`.
3. **Aceptados y falsos positivos**: no los reportes de nuevo, ni con otras palabras. Solo si el
   texto cambió y hay evidencia nueva, y entonces citala.
4. **Lo que cambió**: auditá únicamente las cláusulas y propiedades de la sección «Qué cambió» y las
   que las citan o las citan a ellas, con las preguntas de la ronda ciega (atomicidad,
   verificabilidad, EARS, contradicción, precedencia, idempotencia, errores, propiedades). Si el
   archivo dice que no hay base para comparar, auditá todo el contrato.
5. No recorras ni reportes el resto del contrato.
6. Aplicá el **mismo criterio de severidad** de la ronda ciega: `CRITICAL` o `HIGH` solo para una
   contradicción observable, un comportamiento observable indefinido o una falla de seguridad o de
   datos concreta. Lo demás es `MEDIUM` o `LOW`.

Formato de la respuesta: el mismo de la ronda ciega, incluido el formato obligatorio de informe XS
si el clean-room trae `auditoria-xs-alcance.yaml`. Indicá el origen (`NUEVO` o `REABIERTO R<ronda>-<NN>`)
al comienzo de `qué dice el texto` (`qué dice el contrato` en XS). Antes de la línea de totales,
agregá `Verificados: <N> de <M> corregidos.` Si no hay nada que reportar, decilo explícitamente.
