# Gate 3: showcase y UAT

Gate 3 sólo comienza con una Feature en `CLIENT_SHOWCASE` después de un Gate 2 real `APPROVED`.
Cada entrada Gate 3 vuelve a comprobar que `feature-meta.yaml` referencia el
`validation-report.json` regular del intento aprobado en `gate2-history/`, que el SHA evaluado
sigue cubriendo el código actual y que una corrida CI exitosa ejecutó `verificar_gate2` sobre ese
reporte. La atestación es la corrida de GitHub Actions, no un campo editable del repositorio; una
etiqueta de estado por sí sola no habilita el showcase.

Se ejecuta el guion ficticio con `uv run python -m scripts.showcase.guion` y se genera la planilla
únicamente desde esa evidencia Gate 2 registrada. Si la evidencia no existe, es irregular o no
coincide con el intento aprobado, la generación y el registro se rechazan antes de escribir.

La evidencia de las tres firmas requeridas, **Cliente — IT**, **Cliente — RRHH** y **Spec
Architect**, se conserva en un recibo UAT inmutable y con acceso controlado fuera del repositorio.
El registrador recibe la referencia opaca y el SHA-256 del recibo:

```bash
uv run python -m scripts.showcase.registrar_aceptacion --feature FEAT-000 \
  --recibo-ref UAT-123 --recibo-sha256 <sha256-del-recibo>
```

`feature-meta.yaml` conserva solo `receipt_ref`, `receipt_sha256`, el resultado y la fecha. Nunca
contiene nombres, firmas ni el recibo. Un resultado UAT se registra una sola vez: una segunda
invocación se rechaza y no sobrescribe el recibo. La salida del comando identifica solo la Feature
y el resultado, sin identidades de aprobadores.

Un resultado UAT rechazado entra a triage: bugfix si el contrato ya lo exige, Change Request si
cambia el contrato. Para el bugfix, `set_status --to AGENT_BUILDING` conserva el recibo rechazado
en `gate_3_client_uat_history`, invalida el Gate 2 anterior y exige volver por
`INDEPENDENT_VALIDATION` y una nueva evaluación CI. Un Change Request no usa esa transición. No se
ejecuta Gate 3 ni se crea aceptación durante preparación.
