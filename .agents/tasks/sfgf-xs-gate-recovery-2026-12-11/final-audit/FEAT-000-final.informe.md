## Declaración de alcance XS
- **Scope SHA-256**: `92ee02593f04da7dc23bcd4cd586c8313ae71a923f55cb353f3e94f9de90545e`

## Hallazgos
- **severidad:** `LOW`
  **ámbito:** `FUNCIONAL`
  **cláusulas afectadas:** `REQ-01.5`, `REQ-01.6`
  **decisión aprobada:** `—`
  **pasajes incompatibles:** `—`
  **qué dice el contrato:** La fila de trazabilidad de `PROP-03` la vincula con `REQ-01.1` y `REQ-01.3`, aunque su invariante y estrategia evalúan la frontera de Mayoría de edad, el rechazo `422 ENTRADA_INVALIDA` y la ausencia de filas. La matriz vigente posterior la traza a `REQ-01.5` y `REQ-01.6`. La doble trazabilidad deja inconsistente qué cláusulas verifica la propiedad.
  **recomendación para Spec Architect:** Decidir si abre un Change Request de trazabilidad que unifique la fila de `PROP-03` con la matriz vigente, sin cambiar el comportamiento funcional cerrado.

- **severidad:** `LOW`
  **ámbito:** `FUNCIONAL`
  **cláusulas afectadas:** `REQ-01.5`, `REQ-01.7`
  **decisión aprobada:** `—`
  **pasajes incompatibles:** `—`
  **qué dice el contrato:** La fila de trazabilidad de `PROP-04` la vincula con `REQ-01.3` y `REQ-01.4`, pero su invariante cubre Entradas inválidas, `422 ENTRADA_INVALIDA`, no mutación y no reflexión. La matriz vigente posterior la traza a `REQ-01.5`–`REQ-01.7`. La doble trazabilidad es inconsistente.
  **recomendación para Spec Architect:** Decidir si abre un Change Request de trazabilidad que alinee la fila de `PROP-04` con las cláusulas que declara verificar, sin alterar el enunciado ni la estrategia de la propiedad.

- **severidad:** `LOW`
  **ámbito:** `FUNCIONAL`
  **cláusulas afectadas:** `REQ-01.8`, `REQ-01.10`
  **decisión aprobada:** `—`
  **pasajes incompatibles:** `—`
  **qué dice el contrato:** La fila de trazabilidad de `PROP-05` la vincula con `REQ-01.4`, `REQ-01.2` y `REQ-01.3`, mientras que su invariante inspecciona la exclusión de Datos de la Persona de logs y de respuestas de error. La matriz vigente posterior la traza a `REQ-01.8`–`REQ-01.10`. La doble trazabilidad es inconsistente.
  **recomendación para Spec Architect:** Decidir si abre un Change Request de trazabilidad para que la fila de `PROP-05` cite las cláusulas de exclusión de Datos de la Persona que su enunciado y estrategia declaran verificar.

- **severidad:** `LOW`
  **ámbito:** `PLATAFORMA`
  **cláusulas afectadas:** `—`
  **decisión aprobada:** `—`
  **pasajes incompatibles:** `—`
  **qué dice el contrato:** `REQ-01.13` exige deshabilitar access log y telemetría externa, pero la evidencia operacional no delimita el entorno ASGI, el artefacto de despliegue ni la forma reproducible de capturar todos los registros. El manifiesto ya conserva esta limitación como deuda de plataforma.
  **recomendación para Spec Architect:** Conservar la deuda sin ampliar la Feature XS y decidir su destino en la baseline de plataforma o en una Feature posterior.

- **severidad:** `LOW`
  **ámbito:** `PLATAFORMA`
  **cláusulas afectadas:** `—`
  **decisión aprobada:** `—`
  **pasajes incompatibles:** `—`
  **qué dice el contrato:** Las garantías de protocolo, despliegue y observabilidad que rodean al Alta no tienen una decisión operacional transversal verificable dentro de esta Feature XS. El manifiesto las declara fuera de la ampliación de `FEAT-000` y las conserva como deuda de plataforma.
  **recomendación para Spec Architect:** Decidir el destino en el backlog de plataforma, sin usar esta deuda para ampliar ni bloquear el contrato funcional congelado.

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
