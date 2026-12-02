---
description: Revisa los cambios actuales con severidades fijas y veredicto.
argument-hint: "[contexto]"
allowed-tools: Bash(git diff:*)
---

Revisa los cambios actuales. Contexto adicional: $ARGUMENTS

Resumen del diff:
!`git diff --stat HEAD`

Lee solo los archivos del diff que necesites y responde con tu formato fijo.

Delega la revisión en el subagente `spice-revisor` y devuelve su informe tal cual.

Si el subagente no está disponible, informa de la limitación y deja la comprobación delegada pendiente.
