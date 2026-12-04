---
name: sp-spec
description: Añade o cambia la especificación de una historia nueva o modificada y pide tu aprobación (SDD). Solo cuando el usuario escriba $sp-spec. Uso: $sp-spec SP-xx
---

Especificación de: lo que el usuario escriba después de `$sp-spec`

1. Lee `AGENTS.md`, la historia en `todo/` o `docs/BACKLOG.md` y el prompt de su
   módulo en `prompts/`. Nada de código todavía.
   Si `docs/INFORME.md` falta o no está `aprobado`, para y propón `$sp-inicio`.
   La especificación cita los `RF-xx` que cubre.
2. Pregunta solo lo que falte para que cada criterio sea verificable.
3. Escribe `docs/specs/<ID>.md` con la plantilla `SPEC.md` de la skill
   `examen-proyecto`, en una pantalla, con `Estado: borrador`. Si ya existe, propón
   cambios en vez de sobrescribirla.
4. Resume la especificación y pide aprobación. Solo si la persona la aprueba cambia a
   `Estado: aprobada`.
