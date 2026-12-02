Tarea: {{argumentos}}

1. Lee `AGENTS.md` y, si existe, `docs/RELEVO.md`.
2. Localiza la tarea en `todo/` o `docs/BACKLOG.md` y el prompt de su módulo en
   `prompts/`. Carga solo eso (skill `contexto-por-capas`).
3. Estima si cabe en el presupuesto que queda (skill `fragmentacion`). Si no cabe,
   propón partirla antes de empezar.
4. Repite la tarea y sus criterios de aceptación en 3–5 líneas y espera mi «ok» si
   hay alguna duda de alcance.
5. Implementa con ciclo corto de pruebas. Delega la búsqueda en {{rol:spice-explorador}}.
6. Al terminar: {{rol:spice-revisor}} revisa el diff y {{rol:spice-cronista}} registra la sesión.
