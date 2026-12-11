# Informe de auditoría independiente de especificaciones — FEAT-000

## Resumen

Se recorrieron en orden `requirements.md` §§1–5, `design.md` §§1–5, las propiedades `PROP-01` a `PROP-05` y todas las políticas de `.kiro/steering/`. Las exclusiones explícitas cierran autenticación, autorización por objeto, idempotencia, límite de cuerpo y garantías de concurrencia del ensayo. La especificación no está lista para firma: hay dos contradicciones con resultados HTTP distintos y tres vacíos de verificación o seguridad.

## Hallazgos

- **severidad**: `CRITICAL`
  **cláusula o propiedad afectada**: `requirements.md` §1.1, definición «Entrada inválida», punto 1; tabla de `email`; `REQ-01.1`.
  **qué dice el texto**: La tabla declara que `email` es opcional y que su ausencia equivale a «sin email», mientras que la definición de Entrada inválida dice que el cuerpo es inválido si «falta ... algún campo», sin limitarlo a los obligatorios. Para el mismo `POST /personas` con todos los campos requeridos válidos y sin `email`, `REQ-01.1` ordena un `201` con `email: null`, pero la definición literal ordena `422 ENTRADA_INVALIDA`.
  **cómo corregirlo**: Cambiar «falta ... algún campo» por «falta algún campo obligatorio» y conservar una prueba explícita de Alta sin `email` que espere `201` y `email: null`.

- **severidad**: `CRITICAL`
  **cláusula o propiedad afectada**: `requirements.md` §3, precedencia de respuestas; `design.md` §3.1, `RepositorioPersonasSQL.agregar` y límite transaccional.
  **qué dice el texto**: Requisitos exige `500 ERROR_INTERNO` ante una falla inesperada de persistencia. El diseño, en cambio, convierte cualquier `IntegrityError` de `flush` en `DocumentoDuplicadoError` (`409`). Esas condiciones se solapan: una colisión de la PK `id` o cualquier violación de integridad distinta de `uq_personas_documento` es una falla inesperada de persistencia, pero el diseño la convierte observablemente en `409 DOCUMENTO_DUPLICADO`. Que una colisión de UUID sea «despreciable» no define ni elimina el desenlace.
  **cómo corregirlo**: Traducir a `DocumentoDuplicadoError` solamente la violación de la restricción nombrada `uq_personas_documento`; propagar toda otra `IntegrityError` al handler genérico para obtener `500 ERROR_INTERNO`, con rollback. Declarar y probar ambos caminos sin incluir mensajes de la excepción en respuesta o logs.

- **severidad**: `HIGH`
  **cláusula o propiedad afectada**: `design.md` §4, `PROP-05`, estrategia de captura de logs.
  **qué dice el texto**: El enunciado universal de `PROP-05` declara que revisa registros de «cualquier logger», pero la estrategia solo instala un handler en el logger raíz. Un logger con `propagate=False`, o con su propio handler, no entrega sus `LogRecord` al raíz y queda fuera de la observación. Por tanto la estrategia es más estrecha que el dominio que la propiedad declara y no verifica por completo `REQ-01.4`.
  **cómo corregirlo**: Capturar los registros de cada logger que la aplicación pueda configurar durante la petición, incluidos los no propagados, o restringir explícitamente la arquitectura para que todos los loggers de la aplicación propaguen al raíz y verificar esa restricción. Mantener la inspección del mensaje formateado, `args` y atributos extra.

- **severidad**: `HIGH`
  **cláusula o propiedad afectada**: `design.md` §3.2, configuración `AP_DATABASE_URL`; `design.md` §5, secretos; `.kiro/steering/security-policies.md` §2.4 y defecto recurrente §3.5.
  **qué dice el texto**: El único rechazo de configuración definido es para un valor que no empiece por `sqlite:`. No se define el resultado para un valor que sí tenga ese prefijo pero que el parser o `create_engine` rechace. En ese camino no hay una cláusula que obligue a sustituir la excepción por un texto fijo y sin el valor, aunque la URL se maneja como `SecretStr` y puede contener credenciales. `hide_parameters=True` protege parámetros SQL, no el texto de los errores de creación o parseo de URL.
  **cómo corregirlo**: Validar completamente la URL permitida antes de crear el engine y capturar cualquier error de parseo o creación para relanzar un error de arranque fijo, sin encadenamiento ni valor de entrada. Añadir verificaciones con URLs `sqlite:` malformadas y con componentes que parezcan credenciales, comprobando que no aparecen ni en la excepción ni en logs.

- **severidad**: `HIGH`
  **cláusula o propiedad afectada**: `design.md` §4, `PROP-05`; `requirements.md` `REQ-01.4`.
  **qué dice el texto**: `REQ-01.4` prohíbe Datos de la Persona en todo cuerpo y encabezado de respuestas de error. `PROP-05` solo afirma la ausencia de datos en las respuestas `409` y `422`; la verificación adicional cubre un `500`, pero no declara una comprobación equivalente para `404` y `405`. Esos errores sí forman parte del contrato (`requirements.md` §1.1 y `design.md` §3.2) y pueden coexistir con Datos de la Persona enviados en query o headers, porque la precedencia hace ganar `404`/`405` antes que el `422` de query.
  **cómo corregirlo**: Añadir casos de `404` y `405` con marcadores de Datos de la Persona en query y encabezados, y afirmar que ni cuerpo, ni encabezados ni logs los reflejan. Alternativamente, ampliar formalmente `PROP-05` y su estrategia para cubrir todos los códigos de error del catálogo.

## Conclusión y recomendación

Resolver los dos hallazgos `CRITICAL` antes de fijar los contratos HTTP. Después, ampliar las verificaciones de no reflexión y cerrar el manejo seguro de todos los errores de configuración antes de la firma.

Totales: CRITICAL 2, HIGH 3, MEDIUM 0, LOW 0
