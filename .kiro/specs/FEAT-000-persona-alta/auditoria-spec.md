# Auditoría spec-only — FEAT-000
- **Versión auditada**: `1.0.0`
- **requirements_sha256**: `e7cbff56e9455dcaf33824ad6c2a11b7733aa80a66aabf929c05b33e7befe090`
- **design_sha256**: `dbcdc3b18d9b76de0b8d4463102f3f54a12a9ef93abea08f9c4791cf94714df2`
- **Ejecutor**: `kiro`
- **Modelo**: `gpt-5.6-terra`
- **Familia del auditor**: `openai`
- **Familia del constructor**: `zhipu`
- **Garantías**: sesión de Kiro: el aislamiento (sesión nueva, solo el contrato y el steering) lo declara quien registra; el tooling no lo puede comprobar
- **Hallazgos bloqueantes abiertos**: 5
- **Evidencia**: `auditoria-spec-evidencia.md` (sha256 `e77f24a08deffc4361313e5e437428276a6377f329a82d6d0f15365c162028fd`)
- **Registrado**: 2026-12-11T15:09:22Z por esotomayor-sms

## Resumen
Ronda 2 (ventana, con checklist en el clean-room): 0 CRITICAL, 5 HIGH, 4 MEDIUM. Oráculo de PROP-03 sin rama para años > 9999, dominios de PROP-03/04/05 más estrechos que sus enunciados y falla de commit sin contrato transaccional.
