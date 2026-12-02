---
name: sp-tarea
description: "Trabaja una tarea del backlog cargando solo el contexto que necesita. Solo cuando el usuario escriba $sp-tarea. Uso: $sp-tarea SP-xx"
---

Tarea: lo que el usuario escriba después de `$sp-tarea`

1. Lee `AGENTS.md` y, si existe, `docs/RELEVO.md`.
2. Localiza la tarea en `todo/` o `docs/BACKLOG.md` y el prompt de su módulo en
   `prompts/`. Carga solo eso (skill `contexto-por-capas`).
3. Estima si cabe en el presupuesto que queda (skill `fragmentacion`). Si no cabe,
   propón partirla antes de empezar.
4. Repite la tarea y sus criterios de aceptación en 3–5 líneas y espera mi «ok» si
   hay alguna duda de alcance.
5. Implementa con ciclo corto de pruebas. Delega la búsqueda en el subagente `spice-explorador`.
6. Al terminar: el subagente `spice-revisor` revisa el diff y el subagente `spice-cronista` registra la sesión.
