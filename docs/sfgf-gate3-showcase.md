# Gate 3: showcase y UAT

Gate 3 sólo comienza con `FEAT-000` en `CLIENT_SHOWCASE` después de un Gate 2 real `APPROVED`. Se ejecuta el guion ficticio con `uv run python -m scripts.showcase.guion` y se genera la planilla únicamente desde evidencia Gate 2 registrada. La aceptación se registra con `registrar_aceptacion`; éste preserva todas las firmas y la evidencia de Gate 1. Un resultado UAT rechazado entra a triage: bugfix si el contrato ya lo exige, Change Request si cambia el contrato. No se ejecuta Gate 3 ni se crea aceptación durante preparación.
