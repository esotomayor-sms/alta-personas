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
   cp -r .kiro/steering "$LIMPIO/.kiro/steering"
   ```
   El checklist va porque `requirements.md` lo enlaza: sin él, el auditor lo marca como faltante.
   No copies `tasks.md`, el progreso, las revisiones internas ni el código.
2. **Abrí Kiro sobre `$LIMPIO`** como carpeta raíz, en una sesión nueva y con el modelo elegido.
3. **Pegá el prompt de abajo** y esperá el informe completo.
4. **Guardá la respuesta tal cual** en un archivo fuera del repo (por ejemplo `informe.md`). No la
   edites: es la evidencia que queda registrada.
5. **Contá los hallazgos `CRITICAL` y `HIGH`.** Esos son los bloqueantes. Los `MEDIUM` y `LOW` se
   anotan para la próxima versión y no bloquean.
6. **Registrá la auditoría** en el repo de la Feature:
   ```bash
   uv run python -m scripts.sfgf.registrar_auditoria_spec --feature FEAT-XXX --ejecutor kiro \
       --modelo <ID de /model> --informe informe.md --bloqueantes-abiertos <N> \
       --resumen "<qué se encontró y qué se corrigió>"
   ```
7. **Si hay bloqueantes**, corregí el contrato (otra sesión, no la del auditor), commiteá y repetí
   desde el paso 1 con una **sesión nueva**: cualquier cambio en `requirements.md` o `design.md`
   invalida la auditoría y también el análisis de requisitos (`registrar_analisis`). Con `0`
   bloqueantes, seguí con `sign_gate1`.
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

Formato de la respuesta: una lista con un ítem por hallazgo, con estos campos:
`severidad` (`CRITICAL`, `HIGH`, `MEDIUM` o `LOW`), `cláusula o propiedad afectada`, `qué dice el
texto` y `cómo corregirlo`. Al final, una línea con el total de `CRITICAL`, `HIGH`, `MEDIUM` y
`LOW`. Si recorriste todo y no hay nada que reportar, decilo explícitamente.
## Qué garantiza y qué no
- **No garantiza** que la sesión haya recorrido todas las cláusulas, ni que no haya leído más de lo
  permitido: eso lo controla quien registra. El Gatekeeper lo hace por código.
- **Sí queda registrado**: el modelo y su familia, la del constructor, el hash del contrato
  auditado, el informe completo y quién lo registró.
- **No reemplaza** la firma del cliente: audita el contrato, no la intención del negocio.
