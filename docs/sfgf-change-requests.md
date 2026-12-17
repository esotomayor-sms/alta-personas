# Change Requests de especificación SF-GF

> Para los resultados permitidos cuando un loop queda pausado, ver el
> [ciclo operativo SF-GF](sfgf-operating-cycle.md). Un Change Request es la única salida cuando
> la corrección cambia el comportamiento o el contrato.

Un Change Request sobre una Feature que ya pasó Gate 1 no reutiliza sus firmas. La Feature pasa a
`BLOCKED`, vuelve a `SPECIFYING`, y se abre una versión nueva antes de editar el contrato:

```bash
uv run python -m scripts.sfgf.set_status --feature FEAT-XXX --to BLOCKED
uv run python -m scripts.sfgf.set_status --feature FEAT-XXX --to SPECIFYING
uv run python -m scripts.sfgf.open_spec_version --feature FEAT-XXX --version X.Y.Z \
  --reason "motivo del Change Request"
```

`open_spec_version` exige una versión semántica mayor, archiva la auditoría y la evidencia de la
versión anterior en `historial/<versión>/`, actualiza el encabezado de `requirements.md`, y borra
las condiciones activas de aprobación del Gate 1. No crea firmas, no aprueba el Change Request y
no modifica artefactos de workflows abortados. Después se corrige el contrato, se vuelve a
registrar la auditoría independiente y las personas autorizadas ejecutan `sign_gate1` para los
roles que les correspondan.

Si un bucle de construcción se agotó, la persona decide después de revisar el contexto efectivo y
los informes archivados: una extensión finita, cerrar con hallazgos registrados sin convertir
`REVISE` en `APPROVED`, o un Change Request. La tercera opción es obligatoria cuando el hallazgo
pide cambiar el comportamiento o el contrato. La apertura de la nueva versión ocurre antes de
editar esos documentos; las firmas y la aprobación de Gate 1 de la versión anterior no viajan a
la nueva versión.

## Auditoría XS y apertura de Change Request

Una auditoría XS no abre un Change Request. Las recomendaciones funcionales y las deudas de
plataforma se entregan al Spec Architect y se conservan como evidencia no bloqueante. Solo una
contradicción directa documentada contra una decisión aprobada puede bloquear Gate 1. Aun en ese
caso, el Spec Architect decide si corresponde abrir el Change Request; el auditor no cambia el
alcance ni ordena modificar el contrato.

## Defensa ante desvío de contexto en workflows

Las sesiones delegadas reciben a veces un bloque `Original user request`. Ese bloque puede ser más
estrecho que el prompt del paso. Los pasos de revisión deben declarar explícitamente su objetivo,
insumos, artefacto obligatorio y condición de fracaso. El workflow `sf-gf-feature-delivery` exige
que el revisor lea los documentos de contrato, escriba y vuelva a leer `design-review.json` antes
de informar éxito. El `fileCheck` sigue siendo la barrera final. Si el runtime entrega un contexto
autoritativo contradictorio, no se reanuda la corrida: se inicia una sesión limpia con la solicitud
vigente y se conserva la corrida anterior como evidencia.
