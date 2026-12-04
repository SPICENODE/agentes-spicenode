---
description: Trabaja una tarea del backlog cargando solo el contexto que necesita.
agent: spice
subagent: false
---

Tarea: $ARGUMENTS

1. Lee `AGENTS.md` y, si existe, `docs/RELEVO.md`.
2. Localiza la tarea en `todo/` o `docs/BACKLOG.md` y el prompt de su módulo en
   `prompts/`. Carga solo eso (skill `contexto-por-capas`).
3. Estima si cabe en el presupuesto que queda (skill `fragmentacion`). Si no cabe,
   propón partirla antes de empezar.
4. Repite la tarea y sus criterios de aceptación en 3–5 líneas y espera mi «ok» si
   hay alguna duda de alcance.
5. Puerta SDD, siempre: `docs/INFORME.md` en `Estado: aprobado` y
   `docs/specs/<ID>.md` en `Estado: aprobada` o `verificada`. Si falta algo, no
   implementes: propón `/sp-inicio` o `/sp-spec <ID>`. Nunca apruebes tú por la persona.
6. Implementa con ciclo corto de pruebas. Delega la búsqueda en `@spice-explorador`.
7. Al terminar: `@spice-revisor` revisa el diff contra la especificación; si el
   veredicto es READY, marca `Estado: verificada`. Después `@spice-cronista` registra la sesión.
