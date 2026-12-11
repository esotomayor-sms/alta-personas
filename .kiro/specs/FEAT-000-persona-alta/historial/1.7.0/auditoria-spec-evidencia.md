- **severidad:** CRITICAL
  **cláusula o propiedad afectada:** §1.1, campo `email`; `PROP-01`
  **qué dice el texto:** La tabla de Entrada de Alta declara que `email` tiene tipo JSON «string o `null`», pero la misma regla dice que, si está presente, debe ser string y que «`null` es inválido». Aun así, `PROP-01` clasifica explícitamente como válida una entrada que «lo trae `null`» y exige `201` con `email: null`. Para el mismo cuerpo con `email: null`, el texto permite tanto `422 ENTRADA_INVALIDA` como `201`.
  **cómo corregirlo:** Elegir un único contrato. Si `null` es inválido, cambiar el tipo a `string`, conservar la ausencia como único modo de no informar email y eliminar `null` de `PROP-01`. Si debe admitirse, cambiar la regla de §1.1 para aceptarlo y definirlo como equivalente a ausencia, manteniendo esa semántica en todas las propiedades.

- **severidad:** HIGH
  **cláusula o propiedad afectada:** `REQ-01.13`
  **qué dice el texto:** Exige que la telemetría externa esté «deshabilitada o redactada de body, query y headers sensibles», pero no define qué encabezados son «sensibles». No hay lista, regla de clasificación ni una prohibición verificable de registrar todos los encabezados. Por tanto, la alternativa de telemetría redactada no tiene un resultado comprobable para un encabezado concreto.
  **cómo corregirlo:** Definir una regla observable, por ejemplo prohibir todo encabezado en la telemetría externa, o enumerar los encabezados que deben redactarse y exigir además la ausencia de Datos de la Persona, `Authorization`, claves API y tokens. Declarar la misma regla en la prueba operacional.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** `REQ-01.13`
  **qué dice el texto:** La cláusula Ubiquitous reúne dos resultados independientes: iniciar el ASGI con access log deshabilitado y deshabilitar o redactar la telemetría externa. También añade como otro resultado que la configuración de despliegue y una prueba operacional los verifiquen. No es atómica: una implementación puede cumplir uno de los controles y fallar otro sin que la cláusula permita atribuir una verificación independiente.
  **cómo corregirlo:** Dividirla en cláusulas EARS separadas para access log, telemetría externa y, si se mantiene como requisito, la evidencia operacional de cada una.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** §3, segundo punto de NFR
  **qué dice el texto:** Afirma que «la exclusión de los Datos de la Persona (`REQ-01.4`) y la no reflexión de la entrada (`REQ-01.3`)» cubren PII y errores. `REQ-01.4` solo ordena no persistir ante Documento duplicado y `REQ-01.3` solo define el `409 DOCUMENTO_DUPLICADO`. Las cláusulas que sí tratan esos controles son `REQ-01.8` a `REQ-01.10` y `REQ-01.7`.
  **cómo corregirlo:** Corregir las referencias de trazabilidad a `REQ-01.7` para no reflexión y a `REQ-01.8`–`REQ-01.10` para PII en logs, cuerpos y encabezados de error.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** §3, «Precedencia de respuestas»
  **qué dice el texto:** La precedencia de `POST /personas` es normativa, pero está expresada como una cadena declarativa («gana la primera que aplica») y no usa un patrón EARS con un resultado observable por condición. El texto no formula explícitamente una cláusula del Sistema que permita trazar y verificar cada combinación de condiciones simultáneas.
  **cómo corregirlo:** Expresarla como cláusulas EARS, por ejemplo: `WHEN` el límite se excede, `THE Sistema SHALL` responder `413` antes de enrutar; y, para cada par relevante, `WHEN` ambas condiciones se cumplen, `THE Sistema SHALL` devolver el código ganador. Mantener la tabla u orden como resumen, no como único requisito normativo.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** `CLR-01` y `CLR-02`
  **qué dice el texto:** Ambas clarificaciones sobre Mayoría de edad indican que la cláusula EARS actualizada es `REQ-01.3`. `REQ-01.3` trata exclusivamente una Entrada válida con Documento ya existente y exige `409 DOCUMENTO_DUPLICADO`; no cubre edad ni el cálculo de Hoy. La decisión de edad se materializa en la definición de Entrada inválida y en `REQ-01.5`.
  **cómo corregirlo:** Cambiar la referencia de ambas filas a la definición de Mayoría de edad y a `REQ-01.5` (y a la cláusula de no persistencia que corresponda), o crear una cláusula EARS específica para la validación de edad y trazar las dos clarificaciones a ella.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** `CLR-03`
  **qué dice el texto:** La clarificación de formatos y forma canónica del Documento cita `REQ-01.2` y `REQ-01.3`. Esas cláusulas regulan la respuesta de éxito y el conflicto por duplicado, pero no definen los formatos ni la canonicidad; estos están solo en §1.1. La referencia no permite localizar la regla que se dice haber actualizado.
  **cómo corregirlo:** Trazar `CLR-03` a los campos `tipo_documento` y `numero_documento` de §1.1 y, si se requiere trazabilidad EARS, añadir una cláusula de validación que remita a esas definiciones.

- **severidad:** MEDIUM
  **cláusula o propiedad afectada:** `CLR-05`
  **qué dice el texto:** La decisión de que el `422` use un `detail` fijo para no reflejar claves extra cita `REQ-01.3`. Esa cláusula es el conflicto de Documento duplicado (`409`); la prohibición de incluir valores o claves de una Entrada inválida está en `REQ-01.7`.
  **cómo corregirlo:** Sustituir la referencia por `REQ-01.7` y, si el texto fijo de `detail` es contractual, declararlo también en la cláusula o en el catálogo de errores con trazabilidad explícita a ella.

Totales: CRITICAL 1, HIGH 1, MEDIUM 6, LOW 0.
