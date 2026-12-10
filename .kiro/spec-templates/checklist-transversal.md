# Checklist transversal de una spec (`checklist-transversal.md`)
> Preguntas que casi toda Feature de una API deja sin responder. Estas preguntas no son cláusulas obligatorias:
> cada una se cierra con una cláusula EARS, con una definición o con una exclusión explícita en
> «Fuera de alcance». Lo único que no vale es que **nunca queda sin decir**: un hueco sin respuesta es
> un comportamiento que cada implementador (y cada auditor) interpreta distinto, y se descubre recién
> en el Gate 2. Úsala antes de correr Analyze Requirements y antes de firmar el Gate 1.

## 1. Definiciones
- ¿La longitud de un texto se mide en **code points** o en grafemas? ¿Qué cuenta como **blanco**
  (`str.isspace()`, espacios Unicode, caracteres de ancho cero)? ¿Se guarda el texto recortado o tal
  cual se recibió?
- ¿Cuál es la **forma canónica** de un identificador (mayúsculas, guiones, llaves, prefijos)? ¿Qué
  responde un identificador con otra forma: `404` igual que uno inexistente, o `422`?
- ¿En qué formato y zona se devuelve cada instante? ¿De dónde sale «ahora» (un reloj inyectable)?
- ¿Qué significa cada estado y cuáles son terminales?

## 2. Autenticación y autorización
- ¿Qué rutas son públicas? ¿Qué pasa sin encabezado, con otro esquema, sin token o con dos
  encabezados?
- Por cada claim: ¿es obligatorio?, ¿qué tipo tiene?, ¿cómo se compara? `exp` (entero, no booleano ni
  decimal; vencido si es menor o igual al reloj, con o sin tolerancia), `nbf`, `iat`, `aud` (texto
  exacto o también una lista que lo contenga), `sub` (vacío, solo blancos, largo máximo), `roles`
  (lista vacía, no lista, mayúsculas).
- ¿Qué algoritmos se aceptan? ¿Todas las causas de un `401` responden exactamente igual?
- ¿Un recurso ajeno responde igual que uno inexistente? ¿Quién es el propietario: lo dice el token o
  lo dice el cliente?

## 3. Precedencia de respuestas
- Hacé la **tabla de precedencia** por operación: tamaño del cuerpo, autenticación, existencia de la
  ruta y del método, rol, validación de la entrada, existencia del recurso, estado, versión. ¿Qué
  gana cuando fallan varias a la vez?
- ¿`/health` y las demás rutas públicas siguen la misma regla? ¿Y una ruta inexistente con y sin
  token?

## 4. Validación de entradas
- Por cada campo: tipo estricto (¿un booleano es un entero?), rango, largo, alfabeto, campos extra y
  cuerpo que no es un objeto JSON.
- ¿Qué pasa con parámetros de query desconocidos, repetidos o vacíos? ¿Y con query en endpoints que
  no esperan ninguna?
- ¿Cuál es el tope del cuerpo? ¿Se evalúa antes de autenticar (`413`)?

## 5. Errores y trazabilidad
- ¿Hay un formato único de error (`ProblemDetails`) con código, estado y correlación? ¿Incluye el
  `500` y los errores de rutas inexistentes?
- ¿Algún error **refleja** lo recibido (valores, nombres de campos, identificadores, títulos)?
- ¿Cómo se origina y se propaga el identificador de correlación? ¿Qué se hace con uno inválido o
  repetido?

## 6. Idempotencia
- ¿Qué pasa **sin clave**: se ejecuta sin deduplicar? ¿Qué es una clave inválida, vacía o repetida?
- ¿Cuál es el ámbito de la clave (usuario, operación, recurso)? ¿Qué respuestas **consume la clave**:
  solo las 2xx o también los errores?
- ¿Una repetición devuelve el mismo código y el mismo cuerpo? ¿Se resuelve antes o después de evaluar
  el estado del recurso? ¿Qué pasa con la misma clave y otro cuerpo?
- ¿Expira la clave? Si no, declaralo.

## 7. Concurrencia y consistencia
- ¿Qué garantiza el control optimista ante dos escrituras simultáneas con la misma versión? ¿Cómo se
  prueba, con una carrera forzada?
- ¿Qué pasa con dos creaciones simultáneas con la misma clave? Si el motor no lo permite, declaralo
  **fuera de alcance**.
- ¿Una falla de persistencia deja algo escrito? ¿Libera la clave de idempotencia?

## 8. Configuración y secretos
- ¿Qué variables de entorno hay, cuáles son obligatorias y qué valor tienen por defecto? ¿Qué es un
  valor inválido y qué pasa al arrancar con él?
- ¿Algún error, log o traza incluye el valor de un secreto o de una URL con credenciales?
- ¿La app de documentación (`/docs`, `/openapi.json`) está expuesta?

## 9. Seguridad transversal
- ¿Se registran en logs el token, `Authorization` o datos personales?
- ¿Los encabezados de respuesta revelan versiones o el servidor?
- ¿Los listados tienen tope? Sin paginación, ¿se declara?

## 10. Calidad del contrato
- ¿Cada cláusula es **atómica** (una condición y un resultado)? Una cláusula con cinco condiciones
  no se puede verificar con un test y deja el requisito en estado parcial.
- ¿Cada cláusula tiene un test y cada propiedad una estrategia que cubre el dominio que declara?
- ¿Las propiedades verifican invariantes con un oráculo independiente del código de producción?
- Antes de firmar: ¿`lint_spec` pasa, el análisis de requisitos está registrado con el hash vigente y
  no quedan hallazgos abiertos?
