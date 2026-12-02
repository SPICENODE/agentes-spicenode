---
description: Añade la entrada de esta sesión a docs/AI_LOG.md con datos verificados.
argument-hint: "[notas]"
allowed-tools: Bash(git log:*), Bash(git status:*)
---

Registra la sesión actual en `docs/AI_LOG.md`. Notas del usuario: $ARGUMENTS

Últimos commits:
!`git log --oneline -5`

Estado:
!`git status --short --branch`

Usa tu plantilla. Lo no medido se escribe como «no medido».

Delega el registro en el subagente `spice-cronista`.

Si el subagente no está disponible, informa de la limitación y deja la comprobación delegada pendiente.
