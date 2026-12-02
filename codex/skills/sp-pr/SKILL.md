---
name: sp-pr
description: "Prepara rama, commits y pull request siguiendo el flujo de Git del proyecto. Solo cuando el usuario escriba $sp-pr. Uso: $sp-pr [#issue o descripción]"
---

Prepara la publicación de los cambios actuales. Issue o descripción: lo que el usuario escriba después de `$sp-pr`

Estado actual:
Ejecuta `git status --short --branch` y usa su salida. Si falta el terminal, indica qué consulta queda pendiente.

Sigue tu procedimiento fijo. Pide autorización explícita antes de hacer push o abrir
la pull request.

Delega la operación en el subagente `spice-git`. Antes de cualquier push o PR, pide mi autorización.

Si el subagente no está disponible, informa de la limitación y deja la comprobación delegada pendiente.
