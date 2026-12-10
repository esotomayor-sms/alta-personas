---
inclusion: always
---
# Product Context & Domain Overview (`product.md`)

## 1. Propósito del Producto y Visión de Negocio
- **Nombre del Producto**: `alta-personas`
- **Cliente / Unidad de Negocio**: `SMS (ciclo de prueba)`
- **Problema Central que Resuelve**: `[Describir en 2-3 oraciones el dolor de negocio que resuelve este desarrollo Greenfield]`
- **Métrica Primaria de Éxito (North Star KPI)**: `[Ej. Reducir tiempo de conciliación de 48h a <5 min con 99.9% de exactitud]`

## 2. Actores y Roles del Sistema
| Actor / Rol | Descripción | Nivel de Confianza / Autenticación |
| :--- | :--- | :--- |
| `[Ej. Operador de Comercio]` | `[Gestiona catálogo y órdenes de su propio tenant]` | `[JWT OAuth2 + MFA obligatorio para retiros]` |
| `[Ej. Administrador Plataforma]` | `[Aprueba onboarding KYB y configura comisiones]` | `[SSO Corporativo + Rol RBAC Admin]` |
| `[Ej. Sistema ERP Externo]` | `[Envía webhooks de inventario y consulta liquidaciones]` | `[API Key rotativa + Firma HMAC-SHA256]` |

## 3. Glosario de Lenguaje Ubicuo (DDD Ubiquitous Language)
> **Regla para Agentes**: Utilizar estrictamente estos términos en nombres de clases, tablas, endpoints, variables y documentos de Spec (`requirements.md`, `design.md`, `tasks.md`).

- **`[Término 1, ej. Settlement / Liquidación]`**: `[Definición inequívoca]`
- **`[Término 2, ej. Merchant / Comercio]`**: `[Definición inequívoca]`
- **`[Término 3, ej. Ledger Entry / Asiento Contable]`**: `[Registro inmutable de movimiento financiero; nunca se actualiza ni elimina, solo se compensa]`

## 4. Invariantes Globales de Negocio
1. **Aislamiento Multi-Tenant**: Ningún actor de un `tenant_id` puede leer, inferir ni mutar datos pertenecientes a otro `tenant_id`.
2. **Trazabilidad de Auditoría**: Toda mutación de estado de negocio debe registrar `actor_id`, `timestamp_utc`, `correlation_id` y estado previo/nuevo.
3. **Inmutabilidad Financiera/Transaccional**: `[Definir reglas que jamás pueden violarse en ninguna Feature Spec]`

## 5. Límites del Sistema (Out of Scope Explícito)
- `[Ej. El sistema NO procesa ni almacena datos de tarjetas PAN/CVV (PCI-DSS se delega 100% al tokenizador de la pasarela)]`
- `[Ej. El sistema NO incluye app móvil nativa en la Fase 1]`

## 6. Referencias Vivas del Proyecto
- Mapa Maestro de Features (Unidades de Gestión `1 Spec == 1 Feature`): #[[file:.kiro/specs/_feature-map.md]]
