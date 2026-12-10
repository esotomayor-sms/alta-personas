---
inclusion: always
---
# Product Context & Domain Overview (`product.md`)

## 1. Propósito del Producto y Visión de Negocio
- **Nombre del Producto**: `alta-personas`
- **Cliente / Unidad de Negocio**: `SMS (ciclo de prueba)`
- **Problema Central que Resuelve**: Una mesa de entradas ficticia de SMS anota las personas en planillas sueltas, lo que genera duplicados y no deja registro de quién cargó cada una. `alta-personas` es una API HTTP para dar de alta personas con validación de datos y detección de duplicados.
- **Métrica Primaria de Éxito (North Star KPI)**: Cero Personas duplicadas por Operador y p95 del Alta menor a 300 ms.
## 2. Actores y Roles del Sistema
| Actor / Rol | Descripción | Nivel de Confianza / Autenticación |
| :--- | :--- | :--- |
| Operador de Alta | Da de alta Personas y consulta las que registró él | JWT HS256 con rol `operador` |
| Sistema de Monitoreo | Consulta `GET /health` | Sin autenticación |

Los JWT los emite un proveedor de identidad externo; el producto solo los valida.
## 3. Glosario de Lenguaje Ubicuo (DDD Ubiquitous Language)
> **Regla para Agentes**: Utilizar estrictamente estos términos en nombres de clases, tablas, endpoints, variables y documentos de Spec (`requirements.md`, `design.md`, `tasks.md`).
- **Persona**: Individuo registrado con nombre, apellido, Documento, fecha de nacimiento y email (opcional).
- **Alta**: Operación que crea una Persona. Es la única mutación del producto.
- **Documento**: Par formado por `tipo_documento` (`DNI` o `PASAPORTE`) y `numero_documento`.
- **Operador**: Usuario autenticado (`sub` del JWT) que da de alta. Es el dueño de las Personas que registra.
## 4. Invariantes Globales de Negocio
1. **Aislamiento por Operador**: Ningún Operador puede leer, inferir ni mutar Personas registradas por otro Operador.
2. **Trazabilidad de Auditoría**: Toda mutación de estado de negocio debe registrar `actor_id`, `timestamp_utc`, `correlation_id` y estado previo/nuevo.
3. **Unicidad del Documento por Operador**: Un Operador no puede registrar dos Personas con el mismo Documento; el Alta repetida responde `409`. La unicidad es por Operador y no global, para que el `409` no revele Personas de otro Operador.
4. **Mayoría de Edad**: La Persona tiene 18 años o más según el `Clock`, y su fecha de nacimiento no puede ser futura.
## 5. Límites del Sistema (Out of Scope Explícito)
- El sistema NO modifica ni da de baja Personas: solo hay Alta y consulta de las propias.
- El sistema NO emite tokens ni gestiona usuarios.
- El sistema NO valida Documentos contra registros oficiales (RENAPER).
- El sistema NO incluye interfaz de usuario: es solo API.
- El sistema NO usa datos personales reales: solo datos ficticios.
## 6. Referencias Vivas del Proyecto
- Mapa Maestro de Features (Unidades de Gestión `1 Spec == 1 Feature`): #[[file:.kiro/specs/_feature-map.md]]
