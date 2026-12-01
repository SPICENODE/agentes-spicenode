---
name: sp-registro
description: Añade la entrada de esta sesión a docs/AI_LOG.md con datos verificados. Solo cuando el usuario escriba $sp-registro. Uso: $sp-registro [notas]
---

Registra la sesión actual en `docs/AI_LOG.md`. Notas del usuario: lo que el usuario escriba después de `$sp-registro`

Últimos commits:
Ejecuta `git log --oneline -5` y usa su salida.

Estado:
Ejecuta `git status --short --branch` y usa su salida.

Usa tu plantilla. Lo no medido se escribe como «no medido».

Delega el registro en el subagente `spice-cronista`.
