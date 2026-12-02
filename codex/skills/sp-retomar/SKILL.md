---
name: sp-retomar
description: "Retoma el trabajo desde docs/RELEVO.md sin redescubrir el proyecto. Solo cuando el usuario escriba $sp-retomar. Uso: $sp-retomar [notas]"
---

Retoma el trabajo pendiente. Notas: lo que el usuario escriba después de `$sp-retomar`

Últimos commits:
Ejecuta `git log --oneline -3` y usa su salida. Si falta el terminal, indica qué consulta queda pendiente.

1. Lee `AGENTS.md` y `docs/RELEVO.md`. Nada más hasta que el relevo lo pida.
2. Comprueba que el estado coincide con el relevo (rama, archivos, pruebas).
3. Resume en 3 líneas dónde estamos y continúa por el «siguiente paso».
4. Cuando la tarea termine, vacía `docs/RELEVO.md` dejando solo «Sin relevo pendiente».
