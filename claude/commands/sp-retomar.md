---
description: Retoma el trabajo desde docs/RELEVO.md sin redescubrir el proyecto.
argument-hint: "[notas]"
allowed-tools: Bash(git log:*)
---

Retoma el trabajo pendiente. Notas: $ARGUMENTS

Últimos commits:
!`git log --oneline -3`

1. Lee `AGENTS.md` y `docs/RELEVO.md`. Nada más hasta que el relevo lo pida.
2. Comprueba que el estado coincide con el relevo (rama, archivos, pruebas).
3. Resume en 3 líneas dónde estamos y continúa por el «siguiente paso».
4. Cuando la tarea termine, vacía `docs/RELEVO.md` dejando solo «Sin relevo pendiente».
