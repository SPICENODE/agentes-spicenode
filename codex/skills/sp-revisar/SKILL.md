---
name: sp-revisar
description: "Revisa los cambios actuales con severidades fijas y veredicto. Solo cuando el usuario escriba $sp-revisar. Uso: $sp-revisar [contexto]"
---

Revisa los cambios actuales. Contexto adicional: lo que el usuario escriba después de `$sp-revisar`

Resumen del diff:
Ejecuta `git diff --stat HEAD` y usa su salida. Si falta el terminal, indica qué consulta queda pendiente.

Lee solo los archivos del diff que necesites y responde con tu formato fijo.

Delega la revisión en el subagente `spice-revisor` y devuelve su informe tal cual.

Si el subagente no está disponible, informa de la limitación y deja la comprobación delegada pendiente.
