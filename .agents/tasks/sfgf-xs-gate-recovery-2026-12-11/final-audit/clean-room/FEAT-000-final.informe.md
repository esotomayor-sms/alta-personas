## Declaración de alcance XS
- **Scope SHA-256**: `92ee02593f04da7dc23bcd4cd586c8313ae71a923f55cb353f3e94f9de90545e`

## Hallazgos
- **severidad:** `LOW`
  **ámbito:** `FUNCIONAL`
  **cláusulas afectadas:** `REQ-01.1`, `REQ-01.3`, `REQ-01.5`, `REQ-01.6`
  **decisión aprobada:** `—`
  **pasajes incompatibles:** `—`
  **qué dice el contrato:** La fila de trazabilidad de `PROP-03` la vincula con `REQ-01.1` y `REQ-01.3`, aunque su invariante y estrategia evalúan la frontera de Mayoría de edad, el `422 ENTRADA_INVALIDA` y la ausencia de filas. La matriz vigente posterior la traza a `REQ-01.5` y `REQ-01.6`. La doble trazabilidad deja inconsistente qué cláusulas verifica la propiedad.
  **recomendación para Spec Architect:** Mantener el comportamiento cerrado y unificar la fila de `PROP-03` con la matriz vigente, trazándola a las cláusulas de Entrada inválida y de ausencia de mutación que su enunciado verifica.

- **severidad:** `LOW`
  **ámbito:** `FUNCIONAL`
  **cláusulas afectadas:** `REQ-01.3`, `REQ-01.4`, `REQ-01.5`, `REQ-01.6`, `REQ-01.7`
  **decisión aprobada:** `—`
  **pasajes incompatibles:** `—`
  **qué dice el contrato:** La fila de trazabilidad de `PROP-04` la vincula con `REQ-01.3` y `REQ-01.4`, pero su invariante cubre Entradas inválidas, `422 ENTRADA_INVALIDA`, no mutación y no reflexión. La matriz vigente posterior la traza a `REQ-01.5`–`REQ-01.7`. La doble trazabilidad es inconsistente.
  **recomendación para Spec Architect:** Mantener el comportamiento cerrado y alinear la fila de `PROP-04` con `REQ-01.5`–`REQ-01.7`, sin alterar el enunciado ni la estrategia de la propiedad.

- **severidad:** `LOW`
  **ámbito:** `FUNCIONAL`
  **cláusulas afectadas:** `REQ-01.2`, `REQ-01.3`, `REQ-01.4`, `REQ-01.8`, `REQ-01.9`, `REQ-01.10`
  **decisión aprobada:** `—`
  **pasajes incompatibles:** `—`
  **qué dice el contrato:** La fila de trazabilidad de `PROP-05` la vincula con `REQ-01.4`, `REQ-01.2` y `REQ-01.3`, mientras que su invariante inspecciona la exclusión de Datos de la Persona de logs y de respuestas de error. La matriz vigente posterior la traza a `REQ-01.8`–`REQ-01.10`. La doble trazabilidad es inconsistente.
  **recomendación para Spec Architect:** Mantener el comportamiento cerrado y hacer que la fila de `PROP-05` use `REQ-01.8`–`REQ-01.10`, que son las cláusulas cubiertas por el enunciado y la estrategia declarados.

- **severidad:** `LOW`
  **ámbito:** `PLATAFORMA`
  **cláusulas afectadas:** `—`
  **decisión aprobada:** `—`
  **pasajes incompatibles:** `—`
  **qué dice el contrato:** `REQ-01.13` exige deshabilitar access log y telemetría externa, pero la evidencia operacional no delimita el entorno ASGI, el artefacto de despliegue ni la forma reproducible de capturar todos los registros. El manifiesto ya conserva esta limitación como deuda de plataforma.
  **recomendación para Spec Architect:** Conservar la deuda sin ampliar la Feature XS y derivar la delimitación de la evidencia operacional a la baseline de plataforma o a una Feature posterior.

- **severidad:** `LOW`
  **ámbito:** `PLATAFORMA`
  **cláusulas afectadas:** `—`
  **decisión aprobada:** `—`
  **pasajes incompatibles:** `—`
  **qué dice el contrato:** Las garantías de protocolo, despliegue y observabilidad que rodean al Alta no tienen una decisión operacional transversal verificable dentro de esta Feature XS. El manifiesto las declara fuera de la ampliación de `FEAT-000` y las conserva como deuda de plataforma.
  **recomendación para Spec Architect:** Derivar la decisión al backlog de plataforma, sin usarla para ampliar ni bloquear el contrato funcional congelado.

## Deudas de plataforma
- **id:** `DEUDA-XS-01`
  **tema:** ASGI, access logs y telemetría externa
  **riesgo:** La evidencia operacional de la plataforma no está delimitada por el contrato XS.
  **origen:** `REQ-01.13` y auditoría v1.9.0
  **siguiente destino:** Baseline de plataforma o Feature posterior decidida por el Spec Architect.

- **id:** `DEUDA-XS-02`
  **tema:** Garantías operacionales de protocolo, despliegue y observabilidad
  **riesgo:** Requiere una decisión transversal que excede el Alta de Persona.
  **origen:** Rondas de auditoría Gate 1 v1.2.0 a v1.9.0
  **siguiente destino:** Backlog de plataforma; no ampliar `FEAT-000`.

## Resultado
- **Bloqueantes abiertos:** `0`
**Total: CRITICAL 0, HIGH 0, MEDIUM 0, LOW 5.**
