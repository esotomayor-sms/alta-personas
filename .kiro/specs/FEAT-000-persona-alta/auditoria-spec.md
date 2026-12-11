# Auditoría spec-only — FEAT-000
- **Versión auditada**: `1.0.0`
- **requirements_sha256**: `e7cbff56e9455dcaf33824ad6c2a11b7733aa80a66aabf929c05b33e7befe090`
- **design_sha256**: `9c5984cbb9c8d1ae7e053b09fe9937b55536547659d626df71a74df2ea746c26`
- **Ejecutor**: `kiro`
- **Modelo**: `gpt-5.6-terra`
- **Familia del auditor**: `openai`
- **Familia del constructor**: `zhipu`
- **Garantías**: sesión de Kiro: el aislamiento (sesión nueva, solo el contrato y el steering) lo declara quien registra; el tooling no lo puede comprobar
- **Hallazgos bloqueantes abiertos**: 5
- **Evidencia**: `auditoria-spec-evidencia.md` (sha256 `7086e628108a9fd2fe65ac2828b4b36eee70615d6036a7fac4c5867be2dc947a`)
- **Registrado**: 2026-12-11T15:18:34Z por esotomayor-sms

## Resumen
Ronda 3 (ventana): 2 CRITICAL, 3 HIGH, 0 MEDIUM. email opcional vs. falta de campo, IntegrityError ajena traducida a 409, loggers sin propagar, URL sqlite malformada y datos en 404/405.
