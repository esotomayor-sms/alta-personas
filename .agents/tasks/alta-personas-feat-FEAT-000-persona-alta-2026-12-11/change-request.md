# Change Request formal — FEAT-000 v1.1.0

## Alcance y estado

- Base verificada: `bfea71804adab8341b766648e997c02d2ade04e6`.
- Rama verificada: `feat/FEAT-000-persona-alta`; HEAD inicial igual a la base.
- Transición ejecutada: `AGENT_BUILDING → BLOCKED → SPECIFYING` mediante `set_status`.
- Se abrió la versión `1.1.0` mediante `open_spec_version`; las firmas activas y la auditoría
  spec-only de `1.0.0` quedaron invalidadas. La evidencia anterior se conserva en
  `.kiro/specs/FEAT-000-persona-alta/historial/1.0.0/`.
- Se preservan los artefactos de `wf_f48bebc989dec98c`. No se reanudó el workflow.

## Correcciones aplicadas

- DR-01: el puerto declara `revertir()` y el caso de uso debe invocarlo una vez ante cualquier
  excepción de `agregar` o `confirmar`; el repositorio SQL lo delega a `Session.rollback()`.
- DR-02: se define el camino HTTP de SQLite de pruebas (`sqlite://`, `StaticPool`,
  `check_same_thread=False`, create/drop/dispose por ejemplo) y la propiedad de engine/sessionmaker.
- DR-03: la verificación de configuración de logs se limita a `alta_personas` y sus descendientes;
  la captura de `LogRecord` durante la petición sigue cubriendo todo lo emitido.
- DR-04: se declaran contratos de composición, sesión por request, `Depends`, cierre en `finally`
  y disposición del engine.
- DR-05 no se cambió como corrección de diseño. El encabezado de `requirements.md` cambió solo para
  declarar la nueva versión requerida por el mecanismo formal.

## Hallazgo y defensas del framework

`sign_gate1` impide reemplazar una firma y exigía una nueva versión, pero no existía un comando para
abrirla. `scripts/sfgf/open_spec_version.py` implementa la apertura con invalidación verificable;
`docs/sfgf-change-requests.md` documenta la receta. El workflow requiere ahora que la revisión de
diseño ignore el contexto histórico más estrecho, lea todos los insumos, escriba y relea el JSON, y
falle en lugar de informar éxito si no puede hacerlo. Esto mitiga el desvío causado por un bloque
`Original user request` congelado, sin modificar el runtime propietario de Kiro.

## Verificación no sensible de Gemini

- Entorno de esta sesión: no hay nombres de variables que coincidan con patrones de API key Gemini o
  Google.
- Configuración versionada: `.github/workflows/gate.yml` declara el nombre `GEMINI_API_KEY` solo para
  el job futuro de Gate 2 y acepta `GATEKEEPER_MODEL`; no hay valor versionado.
- Trazas locales: hay archivos históricos de Kiro que mencionan `gemini`; no se leyeron valores ni se
  expusieron contenidos. No hay menciones en `.kiro/workflow-runs/` del repositorio.
- Conclusión acotada: esta ejecución local no recibió una API key Gemini ni seleccionó un modelo
  Gemini. La configuración de CI permite que un Gate 2 futuro use el secreto y modelo configurados,
  por lo que no sería correcto afirmar ausencia global de Gemini.

## Pendiente legítimo

Hace falta una auditoría spec-only nueva, independiente y registrada para la versión 1.1.0. Después,
cliente y arquitecto autorizados deben firmar Gate 1. No se crearon ni suplanted firmas.
