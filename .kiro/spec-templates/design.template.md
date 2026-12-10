# Diseño Técnico y Propiedades de Correctitud (`design.md`) — `[FEAT-XXX]`

> **Trazado a**: [requirements.md](./requirements.md) | **Gobernado por**: `.kiro/steering/structure.md`, `tech.md`, `security-policies.md`

## 1. Visión Arquitectónica de la Feature
`[Resumen técnico conciso de cómo se implementa la Feature respetando la arquitectura limpia/hexagonal del proyecto]`

### Diagrama de Secuencia / Flujo de Componentes
```mermaid
sequenceDiagram
    actor Client as Actor / Cliente
    participant API as Presentation (Router/Schema)
    participant UC as Application (Use Case)
    participant Dom as Domain (Entity/Service)
    participant Repo as Infrastructure (Repository)

    Client->>API: Request (Validación Esquema + Auth Context)
    API->>UC: Ejecuta Comando con tenant_id verificado
    UC->>Repo: Carga estado actual (filtrado por tenant_id)
    UC->>Dom: Ejecuta regla pura de dominio (Invariantes PBT)
    Dom-->>UC: Resultado / Evento de Dominio
    UC->>Repo: Persiste cambios de forma atómica
    UC-->>API: DTO de respuesta
    API-->>Client: HTTP 200/201 (o ProblemDetails RFC 7807)
```

---

## 2. Componentes y Archivos Afectados (Mapa de Impacto)
| Capa | Ruta del Archivo | Acción (`NEW` / `MOD`) | Responsabilidad | Requisitos EARS Cubiertos |
| :--- | :--- | :---: | :--- | :---: |
| **Domain** | `src/modules/<mod>/domain/entities.py` | `NEW` | Entidades y máquinas de estado puras | `REQ-01.1`, `REQ-02.1` |
| **Domain** | `src/modules/<mod>/domain/services.py` | `NEW` | Cálculo e invariantes de negocio | `REQ-01.2`, `REQ-01.3` |
| **Application** | `src/modules/<mod>/application/use_cases.py` | `NEW` | Orquestación transaccional e idempotencia | `REQ-02.2`, `REQ-02.3` |
| **Infrastructure** | `src/modules/<mod>/infrastructure/sql_repository.py` | `NEW` | Persistencia aislada por `tenant_id` | `REQ-SEC-01` |
| **Presentation** | `src/modules/<mod>/presentation/router.py` | `NEW` | Endpoints REST y manejo de errores | Todos |

---

## 3. Contratos de Datos, Modelos y APIs
### 3.1. Modelos de Dominio y Tipos
```python
# Especificar las firmas y estructuras de datos clave
```

### 3.2. Contratos de Entrada/Salida (API / Eventos)
- **Endpoint**: `POST /api/v1/<recurso>`
- **Headers requeridos**: `Authorization: Bearer <token>`, `X-Idempotency-Key: <uuid>`
- **Códigos de respuesta**: `201 Created`, `400 Bad Request`, `403 Forbidden`, `409 Conflict`, `422 Unprocessable Entity`

---

## 4. Correctness Properties (Property-Based Testing — TDD Macro-Loop)

> [!IMPORTANT]
> **Sección Obligatoria de Spec Correctness (Kiro PBT)**:
> Cada propiedad define una **invariante universal** derivada de `requirements.md` que será probada con cientos de entradas generadas automáticamente (`Hypothesis` / `fast-check`) y *shrinking* de contraejemplos.

| ID Propiedad | Tipo de Propiedad | Requisito EARS Vinculado | Enunciado Formal de la Propiedad Universal (Invariante) | Estrategia de Generación (`@given`) |
| :---: | :---: | :---: | :--- | :--- |
| **`PROP-01`** | **Invariante de Dominio** | `REQ-01.1`, `REQ-01.2` | *Para cualquier* conjunto de entradas válidas $X$, el resultado $f(X)$ conserva la suma exacta de centavos y nunca produce valores negativos. | Decimales entre `0.01` y `10^8`, listas de 1 a 100 ítems, tasas de 0% a 100%. |
| **`PROP-02`** | **Rechazo de Frontera Inválida** | `REQ-01.3` | *Para cualquier* entrada fuera del dominio válido (montos $\le 0$, strings vacíos o caracteres de control), el dominio lanza `DomainValidationError` sin mutar el estado. | Números negativos, `0`, `NaN`, strings en blanco, payloads truncados. |
| **`PROP-03`** | **Idempotencia** | `REQ-02.2` | *Para cualquier* comando válido $C$ con clave de idempotencia $K$, ejecutar $procesar(C, K)$ $N$ veces ($N \ge 2$) produce exactamente el mismo estado persistido y respuesta que ejecutarlo 1 sola vez. | Comandos aleatorios repetidos entre 2 y 10 veces con la misma clave $K$. |
| **`PROP-04`** | **Aislamiento Multi-Tenant (Seguridad)** | `REQ-SEC-01` | *Para cualesquiera* dos tenants distintos $T_A \neq T_B$, ningún recurso creado bajo $T_A$ es recuperable ni modificable usando el contexto de seguridad de $T_B$. | Pares de UUIDs garantizados distintos `st.tuples(st.uuids(), st.uuids()).filter(lambda t: t[0] != t[1])`. |

---

## 5. Estrategia de Manejo de Errores y Seguridad
- **Mapeo de Excepciones de Dominio a HTTP**: `[Detallar tabla de conversión a RFC 7807 ProblemDetails]`
- **Controles de Seguridad Aplicados**: `[Detallar cómo se cumplen las políticas de .kiro/steering/security-policies.md]`
