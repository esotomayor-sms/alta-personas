---
inclusion: always
---
# Protocolo del archivo de progreso

Cada Feature en construcción tiene `.kiro/progress/FEAT-XXX.md` (o `BUG-XXX.md`). Ver la plantilla en `.kiro/progress/progress.template.md`.

1. **Al iniciar una sesión sobre una Feature**: leé el progreso para ubicarte y después **verificá** contra el código, los tests, `requirements.md` y `design.md`. Si hay contradicción, mandan el código y los tests; el progreso es solo un índice.
2. **El progreso NO es fuente de verdad.** No lo uses para decidir qué está hecho sin verificar.
3. **Sección "Estado actual"**: la regenera un script (`update_progress.py --generated-only`). No la edites a mano.
4. **Un solo escritor por wave**: actualiza las secciones "Próximo paso", "Decisiones", "Enfoques descartados", "Bloqueos" y "Bitácora" solo al cerrar una wave, no desde tareas paralelas.
5. **Límites**: ~150 líneas, bitácora con las últimas 10 entradas.
6. **Sin secretos ni datos personales**.
7. **Cierre**: al llegar a `RELEASED`, las decisiones vigentes pasan a `design.md` y el progreso se archiva en `.kiro/progress/_archive/`.
8. Una pregunta que cambia el comportamiento acordado se eleva al Spec Architect; no se resuelve acá.
