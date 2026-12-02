---
description: Prepara rama, commits y pull request siguiendo el flujo de Git del proyecto.
argument-hint: "[#issue o descripción]"
allowed-tools: Bash(git status:*)
---

Prepara la publicación de los cambios actuales. Issue o descripción: $ARGUMENTS

Estado actual:
!`git status --short --branch`

Sigue tu procedimiento fijo. Pide autorización explícita antes de hacer push o abrir
la pull request.

Delega la operación en el subagente `spice-git`. Antes de cualquier push o PR, pide mi autorización.

Si el subagente no está disponible, informa de la limitación y deja la comprobación delegada pendiente.
