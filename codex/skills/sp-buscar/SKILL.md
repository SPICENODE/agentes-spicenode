---
name: sp-buscar
description: "Localiza algo en el proyecto y devuelve rutas con línea, sin volcar archivos. Solo cuando el usuario escriba $sp-buscar. Uso: $sp-buscar <qué buscar>"
---

Busca en el proyecto: lo que el usuario escriba después de `$sp-buscar`

Devuelve el resultado con tu formato fijo (rutas con línea, máximo 12).

Delega la búsqueda en el subagente `spice-explorador` y devuelve su resultado tal cual.

Si el subagente no está disponible, informa de la limitación y deja la comprobación delegada pendiente.
