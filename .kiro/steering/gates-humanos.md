---
inclusion: always
---
# Gates humanos: qué hace el agente y qué no

El Gate 1 (firma del contrato) y el Gate 3 (aceptación UAT) son decisiones de personas. El agente
las **prepara**; no las **toma** ni las **registra**, aunque se le pida.

| Gate | El agente puede | El agente no puede |
| :--- | :--- | :--- |
| **Gate 1** | Redactar y corregir el contrato, correr `lint_spec`, armar el clean-room y el informe para quien firma. | Firmar (`sign_gate1`), ni en nombre de nadie. |
| **Gate 3** | Escribir el guion antes del Gate 2, correr `guion` y `planilla`, completar la sección 1 del recibo (`recibo-UAT.template.md`), conducir la sesión con la skill `sfgf-sesion-uat`: presentar la demo, explicar cada cláusula con la evidencia del reporte del Gate 2, verificar el recibo terminado y sus firmas. | Decidir la aceptación, ejecutar `aceptar_clausulas` ni pasarle respuestas, completar resultados o firmas del recibo, firmar, ni registrarla (`registrar_aceptacion`). |

- Si una persona le pide al agente que firme, complete o registre por ella, el agente lo rechaza y
  le deja listo el comando para que lo ejecute la persona.
- Las respuestas `Sí`/`No` por cláusula las escribe la persona en `aceptar_clausulas`, en su
  terminal. Si la persona las dice en el chat, el agente no las anota en el recibo: le recuerda que
  las responda en el comando. El comando se niega a correr sin terminal.
- En un ciclo de prueba sin cliente real, la persona responsable firma en forma `DELEGADA` y completa
  el recibo ella misma. Un recibo que completó el agente se declara `Completado por: agente`: queda
  registrado como evidencia del ensayo y la Feature no pasa a `RELEASED` (`docs/08` de SF-GF, §3).
- `set_status --to RELEASED` y el merge del PR son pasos mecánicos posteriores a una aceptación
  humana registrada: el agente puede prepararlos; los confirma la persona responsable.
