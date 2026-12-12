---
inclusion: always
---
# Product Context & Domain Overview (`product.md`)

## 1. Propósito del Producto y Visión de Negocio
- **Nombre del Producto**: `alta-personas`
- **Cliente / Unidad de Negocio**: `SMS (ciclo de prueba)`
- **Problema Central que Resuelve**: Una mesa de entradas ficticia de SMS anota las personas en planillas sueltas, lo que genera duplicados. `alta-personas` es una API HTTP para dar de alta personas con validación de datos y detección de duplicados.
- **Métrica Primaria de Éxito (North Star KPI)**: Cero Personas duplicadas por Documento y p95 del Alta menor a 300 ms.
## 2. Actores y Roles del Sistema
| Actor / Rol | Descripción | Nivel de Confianza / Autenticación |
| :--- | :--- | :--- |
| Cliente de la API | Da de alta Personas | Sin autenticación en el ensayo (ver «Decisiones del ensayo») |
| Sistema de Monitoreo | Consulta `GET /health` | Sin autenticación |

## 3. Glosario de Lenguaje Ubicuo (DDD Ubiquitous Language)
> **Regla para Agentes**: Utilizar estrictamente estos términos en nombres de clases, tablas, endpoints, variables y documentos de Spec (`requirements.md`, `design.md`, `tasks.md`).
- **Persona**: Individuo registrado con nombre, apellido, Documento, fecha de nacimiento y email (opcional).
- **Alta**: Operación que crea una Persona. Es la única mutación del producto.
- **Documento**: Par formado por `tipo_documento` (`DNI` o `PASAPORTE`) y `numero_documento`.
## 4. Invariantes Globales de Negocio
1. **Unicidad del Documento**: No pueden existir dos Personas con el mismo Documento; el Alta repetida responde `409` con `code = DOCUMENTO_DUPLICADO` y no crea nada.
2. **Mayoría de Edad**: La Persona tiene 18 años o más según el `Clock`, y su fecha de nacimiento no puede ser futura.
## 5. Límites del Sistema (Out of Scope Explícito)
- El sistema NO consulta, lista, modifica ni da de baja Personas: solo hay Alta.
- El sistema NO emite tokens ni gestiona usuarios.
- El sistema NO valida Documentos contra registros oficiales (RENAPER).
- El sistema NO incluye interfaz de usuario: es solo API.
- El sistema NO usa datos personales reales: solo datos ficticios.
## 6. Decisiones del ensayo
Este producto es un ciclo de prueba del framework: su objetivo es recorrer el Gate 2 de punta a punta con una Feature de talla XS. Para eso se recorta el steering de forma explícita (guía 20, §11.2). El resultado no es comparable con el del ciclo 1 (`docs/08` §3).
- **Quedan fuera de alcance** la autenticación JWT, los roles, el acceso por objeto (BOLA), la idempotencia por `X-Idempotency-Key` y la trazabilidad por actor. Se agregarían en Features posteriores. En `tech.md` y `security-policies.md` están marcados como «No aplica en el ensayo».
- **Se mantienen**: validación estricta de entradas (`extra="forbid"`, largos máximos), SQL solo con el ORM, errores `ProblemDetails` que no reflejan los valores recibidos, los datos de la Persona (nombre, apellido, Documento, fecha de nacimiento y email) fuera de los logs y de los mensajes de error, y los secretos solo por entorno.
## 7. Referencias Vivas del Proyecto
- Mapa Maestro de Features (Unidades de Gestión `1 Spec == 1 Feature`): #[[file:.kiro/specs/_feature-map.md]]
