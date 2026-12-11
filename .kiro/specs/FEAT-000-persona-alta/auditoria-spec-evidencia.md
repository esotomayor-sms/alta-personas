# Informe de auditoría independiente de especificaciones — FEAT-000

- **severidad:** HIGH  
  **cláusula o propiedad afectada:** `requirements.md` §1.1, «Claves JSON repetidas»; `checklist-transversal.md` §4  
  **qué dice el texto:** El requisito exige que cualquier clave JSON repetida sea una Entrada inválida y responda `422 ENTRADA_INVALIDA`, con detección previa a Pydantic. El checklist afirma, en cambio, que es una deuda conocida, que el contrato no fija su tratamiento y que no se usa como cobertura contractual.  
  **cómo corregirlo:** Mantener el comportamiento contractual de `requirements.md` y actualizar el checklist para declararlo cerrado, trazado a `REQ-01.5`–`REQ-01.7` y cubierto por `PROP-04`; o, si se pretende diferirlo, eliminar la exigencia y la implementación prevista del requisito y del diseño. No pueden coexistir ambos criterios.

- **severidad:** HIGH  
  **cláusula o propiedad afectada:** Fuera de alcance de `requirements.md` §1, `CLR-04`, `design.md` §1 y `checklist-transversal.md` §7  
  **qué dice el texto:** Requisitos excluye expresamente cualquier garantía para dos Altas simultáneas del mismo Documento. El diseño afirma que el Alta concurrente sigue el mismo camino que el secuencial por la restricción `UNIQUE`, y el checklist afirma que esa restricción «las resuelve». Esto reintroduce una garantía de concurrencia que el alcance niega, sin definir el desenlace observable ante bloqueo, `OperationalError` o carrera.  
  **cómo corregirlo:** Elegir una única política. Si la concurrencia queda fuera de alcance, eliminar las afirmaciones de que `UNIQUE` la resuelve y limitar el diseño a defensa en profundidad sin promesa de respuesta. Si se promete el comportamiento concurrente, especificar los estados y códigos posibles, la transacción y una prueba determinista de carrera.

- **severidad:** HIGH  
  **cláusula o propiedad afectada:** `requirements.md` §1.1, «Límite del cuerpo»; `design.md` §3.2 y §5  
  **qué dice el texto:** El contrato exige que un `Content-Length` ausente, falso o que no sea un entero decimal no negativo llegue a la medición del cuerpo y produzca `413` sólo si el límite real se excede. El diseño deja el servidor ASGI de despliegue fuera de la Feature. Un servidor HTTP puede rechazar un `Content-Length` sintácticamente inválido antes de construir la petición ASGI, normalmente con un `400` que no es `ProblemDetails`; por lo tanto el middleware no puede garantizar el comportamiento ni el formato de error exigidos.  
  **cómo corregirlo:** Delimitar el contrato a peticiones HTTP que el servidor ASGI acepte y declarar la respuesta de errores de protocolo como fuera de la API, o fijar el servidor/configuración que entrega esos encabezados a la aplicación y verificar el comportamiento extremo a extremo. El formato de los errores rechazados antes de ASGI también debe quedar explícitamente definido o excluido.

- **severidad:** HIGH  
  **cláusula o propiedad afectada:** `REQ-01.7`, `PROP-04` y `PROP-05`  
  **qué dice el texto:** `REQ-01.7` prohíbe incluir valores **y claves** de cualquier Entrada recibida. `PROP-04` sólo prueba la ausencia de un marcador, que para claves sólo aparece como clave extra. `PROP-05` comprueba en respuestas `422` cinco nombres o valores de Datos de la Persona, pero no comprueba la clave de entrada `tipo_documento`, que no es un Dato de la Persona según §1.1. Una respuesta de validación que expusiera `tipo_documento` para un error de ese campo podría pasar las verificaciones declaradas.  
  **cómo corregirlo:** Ampliar la propiedad o la verificación concreta para inyectar cada clave permitida y extra como entrada inválida y afirmar que ninguna de las seis claves (`nombre`, `apellido`, `tipo_documento`, `numero_documento`, `fecha_nacimiento`, `email`) ni la clave extra aparece en cuerpo o encabezados del `422`.

- **severidad:** HIGH  
  **cláusula o propiedad afectada:** `REQ-01.8`; `design.md` §5, «PII y logs»  
  **qué dice el texto:** `REQ-01.8` ordena excluir los Datos de la Persona de todo log emitido por el Sistema. El diseño sólo controla los loggers de `alta_personas` y excluye expresamente el access log del servidor ASGI de despliegue. Ese access log puede registrar el objetivo de la petición, incluidos parámetros de query que contienen Datos de la Persona; el propio diseño contempla solicitudes inválidas con marcadores en query. «Fuera del código de esta Feature» no es una exclusión explícita del requisito de seguridad.  
  **cómo corregirlo:** Convertirlo en un requisito operativo verificable: deshabilitar o redactar el access log del servidor de despliegue y de cualquier telemetría de framework, o declarar de forma explícita y aceptada que esos logs no son parte del Sistema. La prueba debe cubrir la configuración seleccionada, no sólo los loggers del paquete.

- **severidad:** MEDIUM  
  **cláusula o propiedad afectada:** `requirements.md` §3; fila de `PROP-05` y trazabilidad de `design.md` §4; `checklist-transversal.md` §§5 y 9  
  **qué dice el texto:** La trazabilidad de privacidad y reflexión está desactualizada. Requisitos atribuye PII y no reflexión a `REQ-01.4` y `REQ-01.3`, que tratan el duplicado y la ausencia de persistencia. La fila de `PROP-05` también se vincula a `REQ-01.4`, `REQ-01.2` y `REQ-01.3`. Las cláusulas que realmente imponen estas conductas son `REQ-01.7` (valores y claves de entrada), `REQ-01.8` (logs), `REQ-01.9` (cuerpos de error) y `REQ-01.10` (encabezados de error).  
  **cómo corregirlo:** Corregir todas las referencias y las marcas de prueba para que `PROP-04` cubra `REQ-01.5`–`REQ-01.7`, y `PROP-05` y las verificaciones complementarias cubran explícitamente `REQ-01.8`–`REQ-01.10`.

- **severidad:** MEDIUM  
  **cláusula o propiedad afectada:** `checklist-transversal.md` §10 frente a `REQ-01.1`–`REQ-01.10`  
  **qué dice el texto:** El checklist declara que hay «4 cláusulas» atómicas y que cada una tiene cobertura. `requirements.md` contiene diez criterios EARS, desde `REQ-01.1` hasta `REQ-01.10`. Esta afirmación permite firmar una cobertura incompleta y contradice el inventario contractual vigente.  
  **cómo corregirlo:** Actualizar el checklist con las diez cláusulas, su condición, resultado, propiedad o prueba concreta asociada y la verificación de atomicidad de la versión vigente.

- **severidad:** MEDIUM  
  **cláusula o propiedad afectada:** Contrato `Clock` de `design.md` §3.1; estrategias de `PROP-01` y `PROP-03`  
  **qué dice el texto:** El contrato de `Clock.now()` y `tech.md` fijan un instante consciente en UTC. Las estrategias de `PROP-01` y `PROP-03` generan un instante UTC y lo proyectan a cualquier zona de `st.timezones()`, por lo que el doble de `Clock` devuelve instantes con zonas que incumplen ese contrato. La propiedad prueba una interfaz distinta de la especificada.  
  **cómo corregirlo:** Definir una sola interfaz. Si `Clock` sólo retorna UTC, generar y entregar UTC en ambas propiedades. Si la aplicación debe aceptar cualquier `datetime` consciente, cambiar el contrato de `Clock` y `tech.md` para decirlo explícitamente y conservar la proyección a zonas como parte del dominio probado.

Total: **CRITICAL 0, HIGH 5, MEDIUM 3, LOW 0**.
