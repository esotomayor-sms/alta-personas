# Diseño Técnico y Propiedades de Correctitud (`design.md`) — `FEAT-000`
> **Trazado a**: [requirements.md](./requirements.md) | **Gobernado por**: `.kiro/steering/structure.md`, `tech.md`, `security-policies.md`
## 1. Visión Arquitectónica de la Feature
El Alta se implementa en el módulo `personas` con las cuatro capas de `structure.md`. La validación de forma (tipos, largos, alfabetos, campos extra, query y `Content-Type`) ocurre en `presentation/`. Un middleware de límite mide como máximo 8.192 bytes crudos y responde `413` globalmente antes de enrutar o entregar el cuerpo a la presentación. La Mayoría de edad es una regla pura de `domain/` que recibe Hoy desde el `Clock`. La unicidad del Documento la garantiza una restricción `UNIQUE` de la base: el servicio no consulta antes de insertar, así el Alta secuencial y la concurrente siguen el mismo camino (`CLR-04`). El servicio confirma una sola vez, al final (`tech.md` §3.2).

En `shared/` se agregan el kernel (`Clock`, `AppError`), la configuración, el engine y la sesión, el middleware de correlación y logging, y los handlers de ProblemDetails. `shared/` no importa nada de `modules/`.
### Diagrama de Secuencia / Flujo de Componentes
```mermaid
sequenceDiagram
    actor Client as Cliente de la API
    participant MW as shared/web (correlación + log)
    participant API as presentation (router + schema)
    participant UC as application (AltaPersona)
    participant Dom as domain (Persona, mayoría de edad)
    participant Repo as infrastructure (RepositorioPersonasSQL)
    Client->>MW: POST /personas
    MW->>MW: límite de cuerpo crudo (413 antes de leer/procesar)
    MW->>API: request con correlation_id
    API->>API: Content-Type, query y esquema estricto (422 ENTRADA_INVALIDA)
    API->>UC: DatosAlta
    UC->>Dom: exigir_mayoria_de_edad(fecha_nacimiento, hoy del Clock)
    Dom-->>UC: ok / PersonaMenorDeEdadError (422)
    UC->>Repo: agregar(Persona con id uuid4)
    Repo-->>UC: ok / DocumentoDuplicadoError (409)
    UC->>Repo: confirmar()
    UC-->>API: PersonaDTO
    API-->>MW: 201 PersonaDTO (o ProblemDetails)
    MW-->>Client: respuesta + X-Correlation-ID
```
---
## 2. Componentes y Archivos Afectados (Mapa de Impacto)
| Capa | Ruta del Archivo | Acción (`NEW` / `MOD`) | Responsabilidad | Requisitos EARS Cubiertos |
| :--- | :--- | :---: | :--- | :---: |
| **Shared** | `src/alta_personas/shared/kernel.py` | `NEW` | `Clock` (Protocol), `RelojSistema`, `AppError` (base con `code`, `status`, `title`, `detail` fijos) | `REQ-01.3`, `REQ-01.4` |
| **Shared** | `src/alta_personas/shared/settings.py` | `NEW` | `Settings` (`database_url: SecretStr`), `Settings.desde_entorno()` | `REQ-01.4` |
| **Shared** | `src/alta_personas/shared/db.py` | `MOD` | `crear_engine(settings)` con `hide_parameters=True`, `StaticPool` para `sqlite://` de tests y fábrica de sesiones | `REQ-01.2`, `REQ-01.4` |
| **Shared** | `src/alta_personas/shared/web/problem.py` | `NEW` | Modelo ProblemDetails y handlers de `AppError`, validación, `404`, `405` y `500` | `REQ-01.2`, `REQ-01.3`, `REQ-01.4` |
| **Shared** | `docs/uvicorn-command.md` | `MOD` | Comando Uvicorn versionado con `--no-access-log`, sin telemetría externa | `REQ-01.13` |
| **Shared** | `src/alta_personas/shared/web/correlation.py` | `NEW` | Middleware: limita el cuerpo crudo a 8.192 bytes, genera primero el `correlation_id` y luego, lo expone en `X-Correlation-ID` y emite una línea de log por petición | `REQ-01.3`, `REQ-01.4` |
| **Domain** | `src/alta_personas/modules/personas/domain/persona.py` | `NEW` | `TipoDocumento`, `Documento`, `Persona`, `exigir_mayoria_de_edad`, `PersonaMenorDeEdadError`, `DocumentoDuplicadoError` | `REQ-01.1`, `REQ-01.2`, `REQ-01.3` |
| **Domain** | `src/alta_personas/modules/personas/domain/ports.py` | `NEW` | `RepositorioPersonas` (Protocol) | `REQ-01.1`, `REQ-01.2` |
| **Application** | `src/alta_personas/modules/personas/application/alta_persona.py` | `NEW` | Caso de uso `AltaPersona`: mayoría de edad, alta y un solo `commit` | `REQ-01.1`, `REQ-01.2`, `REQ-01.3` |
| **Application** | `src/alta_personas/modules/personas/application/dto.py` | `NEW` | `DatosAlta` (comando) y `PersonaDTO` (respuesta) | `REQ-01.1` |
| **Infrastructure** | `src/alta_personas/modules/personas/infrastructure/tabla_personas.py` | `NEW` | Tabla `personas` con `UNIQUE (tipo_documento, numero_documento)` | `REQ-01.2` |
| **Infrastructure** | `src/alta_personas/modules/personas/infrastructure/repositorio_sql.py` | `NEW` | `RepositorioPersonasSQL`: `agregar` (flush, traduce `IntegrityError`), `confirmar` y `revertir` | `REQ-01.1`, `REQ-01.2` |
| **Presentation** | `src/alta_personas/modules/personas/presentation/schemas.py` | `NEW` | `EntradaAltaPersona` (Pydantic estricto, `extra="forbid"`) | `REQ-01.3` |
| **Presentation** | `src/alta_personas/modules/personas/presentation/router.py` | `NEW` | `POST /personas`, chequeo de `Content-Type` y de query | `REQ-01.1`, `REQ-01.3` |
| **Composición** | `src/alta_personas/wiring.py` | `NEW` | Arma `AltaPersona` con su repositorio y sesión por request | `REQ-01.1` |
| **Composición** | `src/alta_personas/app.py` | `MOD` | `crear_app(settings=None, clock=None)`: middleware, handlers, router, `create_all` | Todos |
| **Composición** | `src/alta_personas/main.py` | `NEW` | `app = crear_app(Settings.desde_entorno())` | `REQ-01.4` |
| **Composición** | `src/alta_personas/tables.py` | `MOD` | Importa `tabla_personas` | `REQ-01.2` |
| **Config** | `pyproject.toml` | `MOD` | Quitar `shared/db.py` de `[tool.coverage.run] omit` (ya tiene lógica) | — |
| **Tooling** | `scripts/showcase/__init__.py` | `NEW` | Paquete del guion de demostración del Gate 3 (lo importan los tests de `tests/unit/test_showcase.py`) | — |
| **Tooling** | `scripts/showcase/guion.py` | `NEW` | Pasos del guion de demostración | — |
| **Tooling** | `scripts/showcase/planilla.py` | `NEW` | Planilla de aceptación de la demostración | — |
| **Tooling** | `scripts/showcase/registrar_aceptacion.py` | `NEW` | Registro de la aceptación del cliente en `feature-meta.yaml` | — |
| **CI** | `.github/workflows/gate.yml` | `NEW` | Workflow del Gate 2; `tests/unit/test_showcase.py` verifica que solo corra en CI | — |
| **Workflow** | `.kiro/workflows/sf-gf-feature-delivery.workflow.yaml` | `NEW` | Receta de entrega; `tests/unit/test_validar_workflow.py` verifica sus barreras fail-closed | — |
---
## 3. Contratos de Datos, Modelos y APIs
### 3.1. Modelos de Dominio y Tipos
```python
# shared/kernel.py
class Clock(Protocol):
    def now(self) -> datetime: ...          # aware, UTC

class AppError(Exception):
    code: ClassVar[str]; status: ClassVar[int]; title: ClassVar[str]; detail: ClassVar[str]
    # textos fijos por clase: nunca se construyen con valores recibidos

# modules/personas/domain/persona.py
class TipoDocumento(StrEnum):
    DNI = "DNI"
    PASAPORTE = "PASAPORTE"

@dataclass(frozen=True)
class Documento:
    tipo: TipoDocumento
    numero: str

@dataclass(frozen=True)
class Persona:
    id: UUID
    nombre: str
    apellido: str
    documento: Documento
    fecha_nacimiento: date
    email: str | None
    # __repr__ no incluye Datos de la Persona (solo el id): evita filtrarlos en trazas

class PersonaMenorDeEdadError(AppError): ...   # 422 ENTRADA_INVALIDA
class DocumentoDuplicadoError(AppError): ...   # 409 DOCUMENTO_DUPLICADO

def exigir_mayoria_de_edad(fecha_nacimiento: date, hoy: date) -> None: ...  # lanza PersonaMenorDeEdadError

# modules/personas/domain/ports.py
class RepositorioPersonas(Protocol):
    def agregar(self, persona: Persona) -> None: ...   # flush; IntegrityError -> DocumentoDuplicadoError
    def confirmar(self) -> None: ...                  # commit
    def revertir(self) -> None: ...                   # Session.rollback()

# modules/personas/application/alta_persona.py
class AltaPersona:
    def __init__(self, repositorio: RepositorioPersonas, clock: Clock) -> None: ...
    def ejecutar(self, datos: DatosAlta) -> PersonaDTO: ...

# shared/db.py
def crear_engine(settings: Settings) -> Engine: ...
def crear_sessionmaker(engine: Engine) -> sessionmaker[Session]: ...

# wiring.py
def obtener_alta_persona(request: Request) -> Iterator[AltaPersona]: ...
```
- `Persona.id` se genera con `uuid4()` en el caso de uso.
- Hoy es `clock.now().astimezone(UTC).date()`, calculado en el caso de uso y pasado al dominio.
- **Tabla `personas`**: `id String(36) PK`, `nombre String(100)`, `apellido String(100)`, `tipo_documento String(9)`, `numero_documento String(9)`, `fecha_nacimiento Date`, `email String(254) NULL`; `UniqueConstraint("tipo_documento", "numero_documento", name="uq_personas_documento")`. Todas `NOT NULL` salvo `email`. No hay columnas de instante.
- `RepositorioPersonasSQL.agregar` hace `add` + `flush`. Ante un `IntegrityError` traduce sin hacer rollback; solo la violación de `uq_personas_documento` se traduce a `DocumentoDuplicadoError` `from None` (`409`). SQLite no informa el nombre de la restricción: se reconoce porque el mensaje del driver (`exc.orig.args[0]`) es exactamente `UNIQUE constraint failed: personas.tipo_documento, personas.numero_documento`. Cualquier otro `IntegrityError` (por ejemplo, una colisión de la PK `id`) se relanza y termina en `500 ERROR_INTERNO`, sin su mensaje en la respuesta ni en los logs.
- **Límite transaccional**: `AltaPersona.ejecutar` corre `agregar` y `confirmar` dentro de un `try`; ante cualquier excepción de cualquiera de los dos (incluida una del propio `commit`) llama exactamente una vez a `repositorio.revertir()` y relanza. `RepositorioPersonasSQL.revertir()` delega en `Session.rollback()`. Con SQLite, un `COMMIT` que devuelve error no confirmó la transacción; el rollback explícito la cierra, así que no queda nada persistido.
- **Composición y recursos**: `crear_app` crea una vez el `Engine` y su `sessionmaker`, los guarda como `app.state.engine` y `app.state.sessionmaker`, importa `tables` antes de `metadata.create_all(engine)` y dispone el engine al apagarse. `obtener_alta_persona(request)` abre `session = request.app.state.sessionmaker()`, produce `AltaPersona(RepositorioPersonasSQL(session), request.app.state.clock)` y ejecuta `session.close()` en `finally`; el router recibe el servicio con `Depends(obtener_alta_persona)` y no importa infraestructura. Para el URL de prueba exactamente `sqlite://`, `crear_engine` usa `connect_args={"check_same_thread": False}` y `poolclass=StaticPool`; cada ejemplo crea el esquema antes de `TestClient`, y al terminar ejecuta `metadata.drop_all(engine)` y `engine.dispose()`. El URL de desarrollo sigue siendo `sqlite:///./alta_personas.db`.
### 3.2. Contratos de Entrada/Salida (API / Eventos)
- **Endpoint**: `POST /personas`. La app se crea con `redirect_slashes=False`: `/personas/` responde `404`.
- **Límite y headers**: globalmente antes de enrutar, leer o procesar el cuerpo, el middleware compara `Content-Length` si es un entero decimal no negativo con 8.192 y devuelve `413` si lo supera. Para ausente o falso, consume como máximo 8.193 bytes y devuelve `413` si recibe el byte 8.193; por lo tanto el límite real no depende de ese header. `413` usa ProblemDetails fijo y no refleja la entrada. `Content-Type: application/json` es el único header de aplicación validado (máximo 256 bytes, comparación HTTP case-insensitive de `application/json`, parámetros sintácticamente válidos ignorados; lo demás es 422). Los headers no consumidos se ignoran y no se registran; `X-Correlation-ID` recibido se ignora. No hay autenticación ni `X-Idempotency-Key` en el ensayo.
- **Cuerpo**: Entrada de Alta (`requirements.md` §1.1). `ParseadorJSONSinDuplicados` usa `json.loads(..., object_pairs_hook=...)` y rechaza una clave repetida antes de Pydantic; después `EntradaAltaPersona` usa `ConfigDict(extra="forbid", strict=True)` y valida con `re.fullmatch`, nunca con `re.match`. `fecha_nacimiento` llega como string y se valida contra `[0-9]{4}-[0-9]{2}-[0-9]{2}` antes de convertirla con `date.fromisoformat`. En modo estricto Pydantic no acepta strings JSON para `date`, por eso no se declara como `date`. El número de documento se valida según el tipo con un `model_validator(mode="after")`.
- **Respuesta `201`** (`application/json`):
  ```json
  {"id": "3f2b…-…", "nombre": "…", "apellido": "…", "tipo_documento": "DNI",
   "numero_documento": "30123456", "fecha_nacimiento": "1990-05-17", "email": null}
  ```
- **Códigos de respuesta**: `201 Created`, `404 Not Found`, `405 Method Not Allowed`, `413 Content Too Large` (con `Allow: POST`), `409 Conflict`, `422 Unprocessable Entity`, `500 Internal Server Error`.
- **Documentación**: `docs_url=None` y `redoc_url=None`. `/openapi.json` queda expuesto porque lo usa `gen_openapi` y no contiene secretos ni datos.
- **Configuración**: `AP_DATABASE_URL` (opcional, `SecretStr`, por defecto `sqlite:///./alta_personas.db`). Un valor que no empiece por `sqlite:` hace fallar el arranque con un error de texto fijo que no incluye el valor (`hide_input_in_errors`, relanzado `from None`). Un valor con prefijo `sqlite:` que el parser de URL o `create_engine` rechacen falla igual: los dos se llaman dentro de un `try` que relanza `ConfiguracionInvalida` con texto fijo `from None`, y ese error no se registra con su mensaje. `AP_JWT_SECRET` no aplica en el ensayo.
---
## 4. Correctness Properties (Property-Based Testing — TDD Macro-Loop)
> [!IMPORTANT]
> **Sección Obligatoria de Spec Correctness (Kiro PBT)**:
> Cada propiedad define una **invariante universal** derivada de `requirements.md` que será probada con cientos de entradas generadas automáticamente (`Hypothesis`) y *shrinking* de contraejemplos. Todas se prueban por HTTP (`TestClient` sobre `crear_app` con SQLite en memoria y un `Clock` fijo del test) en `tests/properties/test_persona_alta_pbt.py`. La base de datos es nueva en cada ejemplo.

| ID Propiedad | Tipo de Propiedad | Requisito EARS Vinculado | Enunciado Formal de la Propiedad Universal (Invariante) | Estrategia de Generación (`@given`) |
| :---: | :---: | :---: | :--- | :--- |
| **`PROP-01`** | **Ida y vuelta** | `REQ-01.1` | *Para cualquier* Entrada de Alta válida $E$ y cualquier Hoy entre `1950-01-01` y `2100-12-31` (UTC) en que $E$ cumple la Mayoría de edad, `POST /personas` responde `201`; el cuerpo tiene exactamente las claves `id`, `nombre`, `apellido`, `tipo_documento`, `numero_documento`, `fecha_nacimiento` y `email`; cada campo es igual al de $E$ (`email` es `null` si $E$ no lo trae); `id` cumple `UUID(id).version == 4` y `str(UUID(id)) == id`; y la tabla `personas` pasa a tener exactamente una fila más, con esos valores. | `nombre`/`apellido`: `st.text` de 1 a 100 code points sobre `st.characters(exclude_categories=("C",))`, filtrando los solo blancos. Documento: los dos tipos, cada uno con su alfabeto y todos sus largos (DNI de 7 y 8 dígitos; PASAPORTE de 6, 7, 8 y 9 caracteres). `fecha_nacimiento`: de `1900-01-01` hasta Hoy menos 18 años. `email`: ausente o generado constructivamente con partes no vacías sin `@` ni espacios, cada una de 1 a 126 code points, y longitud total de 3 a 254 code points; `null` es inválido hasta 254 code points. Hoy: instante UTC entre `1950-01-01` y `2100-12-31`, sin proyección a otra zona. |
| **`PROP-02`** | **Unicidad del Documento (modelo)** | `REQ-01.2` | *Para cualquier* secuencia de 1 a 20 Altas válidas cuyos Documentos salen de un pool de 1 a 4 Documentos (para forzar repeticiones), cada Alta responde `201` si su Documento no está en el modelo del test y `409` con `code = DOCUMENTO_DUPLICADO` si ya está, aunque cambien los demás campos; al final la cantidad de filas de `personas` es igual a la cantidad de Documentos distintos, y cada fila conserva los datos de la primera Alta de su Documento. | Listas de 1 a 20 Altas válidas (misma estrategia que `PROP-01`). Los Documentos se eligen de un pool de 1 a 4 pares `(tipo, numero)` generados con todos los largos de cada tipo; el pool incluye pares con el mismo número y distinto tipo (no son el mismo Documento). |
| **`PROP-03`** | **Frontera de Mayoría de edad (oráculo)** | `REQ-01.1`, `REQ-01.3` | *Para cualquier* Hoy entre `1950-01-01` y `2100-12-31` (UTC) y cualquier `fecha_nacimiento` válida por forma (de `1900-01-01` a `9999-12-31`), el Alta responde `201` si y solo si Hoy ≥ $umbral(nac)$, y `422 ENTRADA_INVALIDA` sin crear filas en caso contrario. El oráculo del test es $umbral(nac)$ = `date(nac.year + 18, nac.month, nac.day)`, o el 1 de marzo de `nac.year + 18` si esa fecha no existe (29 de febrero); si `nac.year + 18 > 9999`, el umbral no es representable y la Persona nunca cumple la Mayoría de edad (siempre `422`). El oráculo evalúa esa rama antes de construir la fecha; no usa la fórmula de Edad de producción. | Hoy: instante UTC entre `1950-01-01` y `2100-12-31`, sin proyección a otra zona (Hoy es la fecha UTC del instante). `fecha_nacimiento`: `st.one_of` de fechas uniformes en `[1900-01-01, 9999-12-31]` (incluye futuras y años cuyo umbral pasa de 9999) y de fechas a ±3 días del umbral de Hoy. `@example` fijos: nacidos un 29 de febrero con Hoy en 28 de febrero y 1 de marzo de un año no bisiesto; nacidos exactamente 18 años antes y un día después; `fecha_nacimiento = 9999-12-31` (siempre `422`). |
| **`PROP-04`** | **Rechazo sin mutación ni reflexión** | `REQ-01.3`, `REQ-01.4` | *Para cualquier* Entrada inválida por las condiciones 1 a 3 de §1.1 generada por la estrategia de esta fila dentro de cuerpos de hasta 8.192 bytes (cada familia de mutación cubre su rango completo en ese límite), que contiene un marcador $M$ (en el valor de un campo inválido, como cada una de las seis claves permitidas o como clave extra o como nombre o valor de un parámetro de query), `POST /personas` responde `422` con `Content-Type: application/problem+json`, `code = ENTRADA_INVALIDA` y `status = 422`; incluye claves JSON repetidas detectadas antes de Pydantic; para cualquier cuerpo crudo de más de 8.192 bytes responde `413` con `code = CUERPO_DEMASIADO_GRANDE` y `status = 413`. En ambos casos $M$ no aparece en el cuerpo ni en los encabezados de la respuesta y la cantidad de filas de `personas` no cambia (se siembra una Persona previa para que el conteo no sea trivialmente 0). | $M$ = `"MRK" + secrets.token_hex(8)`. Mutaciones de una Entrada de Alta válida: clave extra; campo obligatorio ausente; tipo equivocado (`st.one_of` de enteros, flotantes, booleanos, listas, objetos y `null` generados); string vacío, solo blancos (`st.text` de blancos), de 101 a 1000 code points (`st.integers(101, 1000)`) o con al menos un carácter `C*` en cualquier posición; `tipo_documento` fuera de la lista (`st.text` filtrado por `not in {"DNI", "PASAPORTE"}`, con `dni` en minúsculas como `@example`); `numero_documento` que no cumple el formato de su tipo (`st.text` de hasta 1000 code points filtrado por `not re.fullmatch` del formato, con un salto de línea final como `@example`); `fecha_nacimiento` que no es una fecha válida de §1.1 (`st.text` filtrado por el predicado de §1.1, más fechas imposibles y fechas anteriores a `1900-01-01` generadas); email que no cumple la expresión de §1.1 (`st.text` filtrado por `not re.fullmatch`) o de 255 a 1000 code points; cuerpo que no es objeto (lista, string, número) o no es JSON; `Content-Type` ausente o cualquier valor que no sea `application/json` con parámetros admitidos: `st.sampled_from` de otros media types (`text/plain`, `application/xml`, `application/x-www-form-urlencoded`, `multipart/form-data`, `application/json-patch+json`, `application/jsonx`) y valores mal formados (`application/`, `;charset=utf-8`, vacío), más `st.text` filtrado por el predicado de §1.1; un parámetro de query; para la rama 413: `Content-Length` decimal superior a 8.192; y cuerpos de 8.193 bytes o más con `Content-Length` ausente o falso. Las estrategias calculan el tamaño UTF-8 del JSON y acotan las mutaciones a cuerpos de hasta 8.192 bytes salvo la familia específica de `413`. |
| **`PROP-05`** | **Datos de la Persona fuera de logs y errores** | `REQ-01.4`, `REQ-01.2`, `REQ-01.3` | *Para cualquier* Alta válida o duplicada generada como en `PROP-01`, menor de edad generada como en `PROP-03` o inválida generada con la estrategia de `PROP-04`, cuyos Datos de la Persona llevan marcadores únicos, ningún registro de log emitido durante la petición (mensaje formateado, `args` y atributos extra de cada `LogRecord`, de cualquier logger) contiene un Dato de la Persona; y en las respuestas `409` y `422`, ni el cuerpo ni los encabezados contienen `nombre`, `apellido`, `numero_documento`, `fecha_nacimiento` ni `email` (el Documento se verifica por su `numero_documento`, ver «Datos de la Persona» en `requirements.md` §1.1). | Altas válidas cuyo `nombre`, `apellido` y `email` incluyen un `token_hex(8)` y cuyo Documento se genera con los dos tipos y todos sus largos (DNI de 7 y 8 dígitos; PASAPORTE de 6, 7, 8 y 9 caracteres). Cada valor se busca completo; la probabilidad de que coincida por azar con un `correlation_id` es del orden de 10⁻⁷. Cada ejemplo hace la Alta y la repite (`409`), y además una variante menor de edad, una inválida y un cuerpo 413 con marcadores elegida con las mutaciones de `PROP-04` (cada causa de Entrada inválida), que conserva los marcadores en los campos que la mutación no toca. Los logs se capturan con un handler propio en el logger raíz con nivel `DEBUG`. El test inspecciona la configuración solo de los loggers `alta_personas` y `alta_personas.*`: todos propagan y no tienen handlers propios. No modifica loggers de pytest, httpx ni FastAPI; además la configuración operacional desactiva o redacta access logs ASGI y telemetría externa. |

**Verificación de las cláusulas fuera de las propiedades** (`tests/unit/` y `tests/integration/`):
- `REQ-01.1`: un Alta concreta por cada `tipo_documento`, con y sin `email`, revisando la fila guardada.
- `REQ-01.2`: un duplicado concreto con otros nombres y email; la fila original queda intacta. El mismo número con otro tipo de documento es un Alta válida. Un `IntegrityError` ajeno a `uq_personas_documento` (colisión forzada de `id` con un `uuid4` fijo) responde `500 ERROR_INTERNO`, no `409`, y no deja filas nuevas.
- `REQ-01.3`: un caso por cada condición de Entrada inválida y para el límite de 8.192 bytes (`413` declarado y real, incluidos `Content-Length` ausente y falso), la precedencia (Entrada inválida y Documento duplicado a la vez dan `422`; menor de edad y duplicado a la vez dan `422`) y `/personas/` y `GET /personas` (`404` y `405` en formato ProblemDetails). Un Alta válida con `Content-Type: application/json; charset=utf-8` responde `201`.
- `REQ-01.4`: el `500` forzado en dos puntos (repositorio cuya conexión falla en `agregar`, y repositorio cuyo `confirmar` lanza `OperationalError`) responde ProblemDetails `ERROR_INTERNO` con `correlation_id` igual al del encabezado, no deja filas y no registra el mensaje de la excepción. `repr(Persona)` no contiene Datos de la Persona. El cuerpo, los encabezados y los logs de ese `500` no contienen ninguno de los Datos de la Persona enviados, que llevan marcadores. El error de arranque con un `AP_DATABASE_URL` inválido no contiene el valor, ni con un prefijo distinto de `sqlite:` ni con URLs `sqlite:` mal formadas, incluida una con componentes con forma de credenciales (`sqlite://usuario:MRK…@host/x`); el valor tampoco aparece en los logs. Los `404` (`/personas/`) y `405` (`GET /personas`) con marcadores de Datos de la Persona en la query y en encabezados no los reflejan en el cuerpo, los encabezados ni los logs.
- Identificador de correlación (`requirements.md` §1.1): en respuestas `201`, `404`, `405`, `409`, `413`, `422` y `500`, `X-Correlation-ID` es un UUID v4 en forma canónica (`str(UUID(v)) == v` y `UUID(v).version == 4`); en cada error es igual al `correlation_id` del cuerpo; dos peticiones seguidas reciben valores distintos; y una petición que envía su propio `X-Correlation-ID` recibe uno nuevo, distinto del enviado.
---
## 5. Estrategia de Manejo de Errores y Seguridad
- **Mapeo de Excepciones de Dominio a HTTP** (todas como ProblemDetails `application/problem+json`; `type` es `about:blank`; `title` y `detail` son textos fijos):

| Origen | Status | `code` | `title` (texto fijo) | `detail` (texto fijo) |
| :--- | :---: | :--- | :--- |
| Límite de cuerpo declarado o real superior a 8.192 bytes | `413` | `CUERPO_DEMASIADO_GRANDE` | `Cuerpo demasiado grande.` | «El cuerpo excede el tamaño permitido.» |
| `RequestValidationError`, JSON inválido, claves repetidas, `Content-Type` o query no admitidos | `422` | `ENTRADA_INVALIDA` | `Entrada inválida.` | «La entrada no es válida.» |
| `PersonaMenorDeEdadError` | `422` | `ENTRADA_INVALIDA` | `Entrada inválida.` | «La entrada no es válida.» |
| `DocumentoDuplicadoError` | `409` | `DOCUMENTO_DUPLICADO` | `Documento duplicado.` | «Ya existe una Persona con ese Documento.» |
| Ruta inexistente | `404` | `RECURSO_NO_ENCONTRADO` | `Recurso no encontrado.` | «El recurso no existe.» |
| Método no admitido | `405` | `METODO_NO_PERMITIDO` | `Método no permitido.` | «El método no está permitido.» |
| Cualquier otra excepción | `500` | `ERROR_INTERNO` | `Error interno.` | «Error interno.» |

  El handler de `422` descarta `exc.errors()` (incluye `input` y claves recibidas) y nunca lo serializa ni lo registra.
- **Controles de Seguridad Aplicados** (`security-policies.md`):
  - **Validación estricta** (§2.2): el único header de aplicación consumido es `Content-Type`; los demás se ignoran según el alcance que permite la política. El middleware limita el cuerpo crudo a 8.192 bytes antes de procesarlo. `extra="forbid"`, `strict=True`, largos máximos, enum cerrado y `re.fullmatch` con clases ASCII explícitas (`[0-9]`, no `\d`, que acepta dígitos Unicode). Defecto recurrente §3.1.
  - **Inyección SQL** (§2.3): solo Core/ORM de SQLAlchemy con parámetros enlazados; no hay SQL de texto ni migraciones (esquema con `metadata.create_all`).
  - **PII y logs** (§2.4): el middleware registra una línea por petición con método, plantilla de ruta, status, duración y `correlation_id`, sin cuerpo ni query. El `500` registra solo el nombre de la clase de la excepción y el `correlation_id`, sin mensaje ni traceback (un `IntegrityError` puede traer parámetros). El engine usa `hide_parameters=True` y `echo=False`. `Persona.__repr__` no muestra datos. El logger `alta_personas` y todo logger `alta_personas.*` usan `propagate=True` y no tienen handlers propios; el código de `src/alta_personas` no configura otros loggers. El despliegue versionado usa Uvicorn con `--no-access-log`; no se permite telemetría externa en el ensayo. La app no registra excepciones con su mensaje en ningún logger, y no agrega telemetría ni logs de acceso del framework (defecto recurrente §3.4). El servidor ASGI de despliegue no está en `pyproject.toml`; su access log queda fuera del código de esta Feature.
  - **Errores** (§2.6): ProblemDetails sin stack traces, tablas ni versiones; el `500` lleva `correlation_id` en el encabezado y en el cuerpo.
  - **Secretos** (§2.4 y defecto §3.5): `AP_DATABASE_URL` como `SecretStr`, errores de configuración sin el valor y `from None`. No hay secretos en el código ni en los tests.

### Trazabilidad de cláusulas atómicas v1.3.0
`REQ-01.5`, `REQ-01.6` y `REQ-01.7` se verifican por `PROP-03`, `PROP-04` y las pruebas concretas de §4; `REQ-01.11` y `REQ-01.12` se verifican con fallas de agregar y confirmar; `REQ-01.8`, `REQ-01.9` y `REQ-01.10` se verifican por `PROP-05` y las pruebas de logs, cuerpos y encabezados de error. `REQ-01.1` y `REQ-01.2` conservan `PROP-01`; `REQ-01.3` y `REQ-01.4`, `PROP-02`.

### Contrato operacional de logs
El despliegue ASGI usa `--no-access-log` (o el ajuste equivalente `access_log=False`); toda telemetría externa queda deshabilitada antes de emitir. La prueba operacional inspecciona la configuración de despliegue y fuerza una petición con marcadores en body y query, verificando ausencia en los registros capturados. `REQ-01.8`–`REQ-01.10` se trazan a `PROP-05`; `REQ-01.13` a esa prueba operacional. La matriz vigente es: `PROP-01`→`REQ-01.1-.2`, `PROP-02`→`.3-.4`, `PROP-03`→`.5-.6`, `PROP-04`→`.5-.7`, `PROP-05`→`.8-.10`; fallas de infraestructura→`.11-.12`.

## 6. Decisiones de implementación
> Promovidas desde `.kiro/progress/FEAT-000.md` al cierre (`RELEASED`, contrato `1.9.0`). Verificadas
> contra el código liberado (`v0.1.1`). No cambian el contrato: precisan cómo se cumple.

| ID | Decisión vigente | Motivo | Requisito / Propiedad |
| :---: | :--- | :--- | :---: |
| `D-01` | `PersonaDTO` usa Pydantic v2 con `strict=True`. | Consistencia con `EntradaAltaPersona` y tipos estrictos. | `REQ-01.2` |
| `D-02` | `MiddlewareCorrelacion` compara `Content-Length` con 8.192 antes de leer el cuerpo y responde `413`. | No leer cuerpos que se declaran demasiado grandes. | `REQ-01.5` |
| `D-03` | El router parsea el JSON con `object_pairs_hook` y rechaza claves repetidas antes de Pydantic. | `requirements.md` §1.1: claves repetidas son Entrada inválida. | `REQ-01.5` |
| `D-04` | `EntradaAltaPersona.tipo_documento` es `Literal["DNI", "PASAPORTE"]`, no el enum `TipoDocumento`. | Pydantic en modo estricto no convierte un string JSON a enum. | `REQ-01.5` |
| `D-05` | El repositorio traduce `IntegrityError` a `DocumentoDuplicadoError` solo para `uq_personas_documento`. | Otro `IntegrityError` (p. ej. colisión de `id`) es `500`. | `REQ-01.3` |
| `D-06` | `email` rechaza `null` explícito con `model_validator(mode="before")`; ausente es válido. | §1.1 distingue `null` de ausencia. | `REQ-01.5` |
| `D-07` | `fecha_nacimiento` se valida con `date.fromisoformat()` y piso `1900-01-01`. | §1.1: fecha de calendario válida y límite inferior. | `REQ-01.5` |
| `D-08` | `Content-Type` sigue la gramática de RFC 9110 (token, quoted-string con quoted-pair, OWS), con máximo 256 bytes, `application/json` sin distinción de mayúsculas y parámetros válidos ignorados (incluidos los vacíos entre `;`). La expresión no tiene ambigüedad para evitar ReDoS. | §1.1: parámetros sintácticamente válidos se ignoran (Gate 2 intento 5, `AGY-FUNC-001`). | `REQ-01.1`, `REQ-01.5` |
| `D-09` | El log de petición usa la plantilla de ruta o `<unmatched>`, nunca el path recibido. | No filtrar datos de la URL. | `REQ-01.8` |
| `D-10` | El router obtiene el caso de uso desde `wiring.obtener_alta_persona()`. | `presentation/` no importa `infrastructure/`. | Arquitectura |
| `D-11` | Los tests de propiedades no fijan `max_examples`: manda el perfil de Hypothesis. | El perfil `gate` controla los 500 ejemplos. | `PROP-01` a `PROP-05` |
| `D-12` | **Reemplazada.** El límite real de 8.192 bytes lo mide solo `MiddlewareCorrelacion` (`_leer_cuerpo_acotado`); el chequeo posterior del router se quitó por inalcanzable. | Gate 2 intento 5, `AGY-QUAL-002`. | `REQ-01.5` |
| `D-13` | `app.py` importa `alta_personas.tables` antes del lifespan. | Registrar las tablas en la metadata en un arranque limpio. | `REQ-01.2` |
| `D-14` | El cuerpo se decodifica como UTF-8 estricto antes de parsear; UTF-16 y UTF-32 son `422`. | El JSON de la API es UTF-8. | `REQ-01.5` |
| `D-15` | `MiddlewareCorrelacion` contiene toda excepción de la petición: registra solo la clase y el `correlation_id`, responde el ProblemDetails `500` y **no la relanza** (Starlette la relanzaría y Uvicorn registraría el traceback). | Gate 2 intento 5, `AGY-SEC-001`. | `REQ-01.8`, `REQ-01.11` |
| `D-16` | Un `RecursionError` del parser JSON es Entrada inválida (`422`). | Gate 2 intento 5, `AGY-SEC-002`. | `REQ-01.5` |
| `D-17` | Un JSON con surrogates sueltos en claves o strings es Entrada inválida (`422`); se revisa sin recursión. | No es JSON interoperable ni se puede guardar como UTF-8 (`AGY-SEC-003`). | `REQ-01.5` |
| `D-18` | `405` y `413` responden con `Allow: POST`. | §3.2 de este diseño (`AGY-FUNC-004`). | `REQ-01.10` |
| `D-19` | `Settings.desde_entorno` relanza un error de carga como `ConfiguracionInvalida` de texto fijo, `from None`. | `security-policies.md` §3.5 (`AGY-SEC-004`). | `REQ-01.8` |
