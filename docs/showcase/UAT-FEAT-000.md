# Planilla de aceptación (Gate 3) — `FEAT-000`: Alta de persona

> Generada por `scripts/showcase/planilla.py`. No editar a mano: se regenera desde el contrato.

| Dato | Valor |
| :--- | :--- |
| Versión del contrato | `1.9.0` |
| Hash congelado de `requirements.md` | `3fc04a683a4d2200…` |
| Gate 2 | `APPROVED en el intento 6 · commit ab9db91` |
| Cláusulas | 13 (4 se ven en el guion; 9 se aceptan sobre Gate 2) |
| Estado actual | `CLIENT_SHOWCASE` |

## Cómo se usa
1. Se corre el guion con `uv run python -m scripts.showcase.guion --pausa`. Entre pasos,
   el operador confirma con Enter. Para automatización sin pausas se usa `--no-interactivo`.
2. En cada paso, quienes aceptan por **Cliente — IT** y **Cliente — RRHH** marcan **Sí** en las
   cláusulas que el paso demuestra.
3. Las cláusulas marcadas "Evidencia técnica (Gate 2)" se revisan sobre el reporte del Gate 2
   (`validation-report.md`): son comportamientos que una demo no puede mostrar (concurrencia,
   logs, límites de tamaño, orden de validaciones).
4. Una cláusula marcada **No** se anota en *Observaciones* y va a triage: si el sistema no hace
   lo que la cláusula dice, es un **bug** (se corrige sin cambiar el contrato); si la cláusula no
   dice lo que el negocio necesita, es un **Change Request** (nueva versión del contrato).

## Cláusulas
| ID | Patrón | Cláusula | Dónde se ve | Gate 2 | Acepta | Observaciones |
| :---: | :---: | :--- | :--- | :---: | :---: | :--- |
| `REQ-01.1` | Event-Driven | `WHEN el Cliente de la API envía POST /personas con una Entrada de Alta válida cuyo Documento no está registrado, THE Sistema SHALL persistir exactamente una Persona nueva con los valores recibidos.` | Paso 1 | — | ☐ Sí ☐ No | |
| `REQ-01.2` | Event-Driven | `WHEN el Cliente de la API envía POST /personas con una Entrada de Alta válida cuyo Documento no está registrado, THE Sistema SHALL responder 201 con id UUID v4 canónico y los campos nombre, apellido, tipo_documento, numero_documento, fecha_nacimiento y email.` | Paso 2 | — | ☐ Sí ☐ No | |
| `REQ-01.3` | Unwanted Behavior | `IF la Entrada de Alta es válida y ya existe una Persona con el mismo Documento, THEN THE Sistema SHALL responder 409 con code DOCUMENTO_DUPLICADO.` | Paso 3 | — | ☐ Sí ☐ No | |
| `REQ-01.4` | Unwanted Behavior | `IF la Entrada de Alta es válida y ya existe una Persona con el mismo Documento, THEN THE Sistema SHALL no persistir ningún cambio.` | Paso 4 | — | ☐ Sí ☐ No | |
| `REQ-01.5` | Unwanted Behavior | `IF la petición a POST /personas es una Entrada inválida, THEN THE Sistema SHALL responder 422 con code ENTRADA_INVALIDA.` | Evidencia técnica (Gate 2) | — | ☐ Sí ☐ No | |
| `REQ-01.6` | Unwanted Behavior | `IF la petición a POST /personas es una Entrada inválida, THEN THE Sistema SHALL no persistir ningún cambio.` | Evidencia técnica (Gate 2) | — | ☐ Sí ☐ No | |
| `REQ-01.7` | Unwanted Behavior | `IF la petición a POST /personas es una Entrada inválida, THEN THE Sistema SHALL no incluir valores ni claves de la entrada recibida en la respuesta.` | Evidencia técnica (Gate 2) | — | ☐ Sí ☐ No | |
| `REQ-01.8` | Ubiquitous | `THE Sistema SHALL excluir los Datos de la Persona de todo registro de log que emita.` | Evidencia técnica (Gate 2) | — | ☐ Sí ☐ No | |
| `REQ-01.9` | Ubiquitous | `THE Sistema SHALL excluir los Datos de la Persona de todo cuerpo de respuesta de error.` | Evidencia técnica (Gate 2) | — | ☐ Sí ☐ No | |
| `REQ-01.10` | Ubiquitous | `THE Sistema SHALL excluir los Datos de la Persona de todo encabezado de respuesta de error.` | Evidencia técnica (Gate 2) | — | ☐ Sí ☐ No | |
| `REQ-01.11` | Unwanted Behavior | `IF ocurre una falla inesperada después de iniciar el caso de uso, THEN THE Sistema SHALL responder 500 con code ERROR_INTERNO y ProblemDetails seguro con correlation_id.` | Evidencia técnica (Gate 2) | — | ☐ Sí ☐ No | |
| `REQ-01.12` | Unwanted Behavior | `IF ocurre una falla inesperada después de iniciar el caso de uso, THEN THE Sistema SHALL no persistir ningún cambio.` | Evidencia técnica (Gate 2) | — | ☐ Sí ☐ No | |
| `REQ-01.13` | Ubiquitous | `THE Sistema SHALL iniciar el servidor ASGI con access log deshabilitado y la telemetría externa deshabilitada; no se permite telemetría externa en el ensayo; la configuración de despliegue y una prueba operacional verifican esta condición.` | Evidencia técnica (Gate 2) | — | ☐ Sí ☐ No | |

## Recibo de aprobación
La evidencia de las firmas de **Cliente — IT**, **Cliente — RRHH** y **Spec Architect** queda en
un recibo UAT inmutable y con acceso controlado, fuera de este repositorio. No se escriben nombres
ni firmas en esta planilla ni en `feature-meta.yaml`. Al registrar el resultado se conserva solo la
referencia opaca y el SHA-256 del recibo.

> Con una aceptación registrada, la Feature puede pasar de `CLIENT_SHOWCASE` a `RELEASED` (merge y
tag de versión).
