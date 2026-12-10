---
inclusion: fileMatch
fileMatchPattern: ["**/*test*", "**/*spec*", "src/**/*.py", ".kiro/specs/**/*.md"]
---
# Agentic TDD & Property-Based Testing Standards (`testing-tdd.md`)

## 1. Disciplina Obligatoria de Doble Bucle TDD en Kiro
Todo desarrollo de una Feature Spec (`.kiro/specs/FEAT-XXX/`) debe cumplir el flujo **Test-First**:
1. **Primero los Contratos y Tests (Fase RED)**: Antes de implementar la lógica de negocio en `src/`, se deben crear las firmas/interfaces y escribir los tests unitarios (`tests/unit/`) y los *Property-Based Tests* (`tests/properties/`) que verifican los criterios EARS de `requirements.md` y las propiedades de `design.md`.
2. **Luego la Implementación Mínima (Fase GREEN)**: Escribir el código limpio en `src/` hasta que todos los tests unitarios y de propiedades pasen.
3. **Finalmente Shrinking y Refactor (Fase REFACTOR)**: Si `hypothesis` / `fast-check` encuentra un contraejemplo, analizar el caso mínimo reducido (*shrunk counterexample*) y corregir la lógica de dominio.

## 2. Reglas para Property-Based Testing (Spec Correctness)
Cada propiedad `PROP-XX` declarada en `design.md` debe tener un test ejecutable en `tests/properties/test_<feature>_pbt.py`:
- Utilizar generadores compuestos (`@given(st.builds(...))`) que representen fielmente el espacio de entradas válido e inválido del dominio (incluyendo decimales extremos, strings Unicode, colecciones vacías y límites de fechas).
- Verificar **invariantes reales** (conservación de totales, idempotencia, simetría de serialización, monotonicidad, cumplimiento de máquinas de estados), nunca repetir la misma fórmula de producción dentro del test.
- **Prohibido** usar `assume()` para descartar más del 20% de los casos generados; construir estrategias (`SearchStrategy`) precisas.
- **La estrategia cubre el dominio declarado**: si `design.md` dice "fechas de 1970 a 2100" o "cualquier zona horaria", la estrategia lo cubre entero. Una estrategia más estrecha que lo declarado es una propiedad `WEAK` en el Gate 2 (fue la causa más frecuente de rechazo en el ciclo de prueba).
- **Instantes reales**: un instante se genera como UTC y se proyecta a una zona (`st.builds(lambda dt, z: dt.replace(tzinfo=UTC).astimezone(z), st.datetimes(), st.timezones())`). Una hora local generada directamente puede caer en un salto o una repetición de horario de verano y no es un instante.
- **Contraejemplos fijos**: todo contraejemplo que encuentre Hypothesis (en la construcción o en el Gate) se fija con `@example(...)` junto a la propiedad, para que no dependa de la base de ejemplos local.
- **Oráculo independiente**: el test no importa la tabla de transiciones ni la fórmula de producción que verifica; usa un modelo de referencia propio (en máquinas de estados, `RuleBasedStateMachine` con el modelo en el propio test).

## 3. Reglas "Anti-Gaming" (Auditadas por el Gatekeeper en Antigravity)
El validador independiente rechazará (`verdict: REJECTED`) cualquier entrega que incurra en:
1. **Tests Tautológicos**: Mockear la misma clase o función que es objeto de la prueba.
2. **Aserciones Vacías**: Tests que solo comprueban `assert res is not None` sin verificar las postcondiciones del criterio EARS.
3. **Hardcoding de Casos de Prueba**: Incluir condicionales en `src/` acoplados a valores literales de los tests.
4. **Modificación de un Test para Ocultar un Bug**: Si un test derivado de una cláusula EARS falla, se corrige `src/`, nunca se debilita la aserción del test.

## 4. Trazabilidad, carreras y mutaciones
1. **Marcas de trazabilidad**: todo test lleva `@pytest.mark.req("FEAT-XXX:REQ-YY.Z")` y, si verifica una propiedad, `@pytest.mark.prop("FEAT-XXX:PROP-NN")`, registradas en `pyproject.toml`. Ayudan al auditor a ubicar la evidencia (que igual lee el cuerpo del test).
2. **Toda cláusula tiene su test**, incluidas las de rechazo (`IF ... THEN 404/409/422`), las de orden de validaciones y las de idempotencia. Una cláusula sin test es `PARTIAL` aunque el código la cumpla.
3. **Carreras deterministas**: una garantía "también ante peticiones concurrentes" se prueba forzando el interleaving (la petición A se retiene con sus bloqueos tomados mientras B compite; se espera ver a B bloqueada en `pg_stat_activity`) y cubriendo los dos desenlaces: A confirma a tiempo, o vence el límite de espera de B. Un test de carrera con hilos "a ver qué pasa" no prueba nada.
4. **Mutación de los arreglos críticos**: al corregir un defecto de concurrencia, seguridad o tiempo, se revierte el arreglo localmente y se confirma que el test nuevo falla por la razón correcta; después se restaura. Se registra en el progreso de la Feature.
5. **Perfil `gate` antes del Gate 2**: la suite completa con `--hypothesis-profile=gate` corre localmente antes de pasar a `INDEPENDENT_VALIDATION`; con 500 ejemplos aparecen contraejemplos que 50 no encuentran.
