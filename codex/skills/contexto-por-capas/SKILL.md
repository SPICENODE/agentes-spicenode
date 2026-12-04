---
name: contexto-por-capas
description: Cómo cargar solo el contexto que necesita una tarea en un proyecto con el método SPICENODE (AGENTS.md, todo/, prompts/, ADR). Úsala al empezar cualquier tarea.
---

# Contexto por capas

La documentación del proyecto es la memoria de la IA. Se lee como una pirámide:
arriba poco y siempre; abajo mucho y solo si la tarea lo pide.

| Capa | Archivo                                   | Cuándo se lee                         |
| ---- | ----------------------------------------- | ------------------------------------- |
| 1    | `AGENTS.md`                               | Siempre. Es corto a propósito.        |
| 2    | `docs/ARCHITECTURE.md`, `docs/GIT_WORKFLOW.md` | Si la tarea toca estructura o Git. |
| 3    | Tarea en `todo/` o `docs/BACKLOG.md`      | Siempre que haya tarea.               |
| 3b   | `docs/specs/<ID>.md`                      | Siempre que exista para la tarea.     |
| 4    | `prompts/00-contexto.md` + prompt del módulo | Al implementar.                    |
| 5    | `docs/decisiones/ADR-*.md`, `docs/CONTEXT.md` | Solo si la tarea los cita o los cambia. |
| 6    | `docs/AI_LOG.md`, `docs/RELEVO.md`        | `RELEVO` al retomar; `AI_LOG` para buscar algo concreto. |

## Reglas para no gastar tokens

1. **No explores a ciegas.** Antes de leer un archivo, decide por qué lo necesitas.
   Para localizar, usa búsqueda o el subagente `spice-explorador`.
2. **Lee fragmentos.** Si un archivo es largo, lee la sección que importa.
3. **Referencia, no pegues.** En tus respuestas cita `ruta:línea`.
4. **No releas.** Lo que ya está en la conversación no se vuelve a cargar.
5. **Lo decidido no se discute.** Si hay un ADR, se aplica. Cambiarlo es una tarea aparte.
6. **Contexto estable = caché.** No reordenes ni reescribas los documentos de las
   capas 1–2 durante una sesión: si no cambian entre turnos, el proveedor los sirve
   desde caché y cuestan mucho menos.

## Si falta una capa

Si la tarea necesita información que no está escrita, pregunta al usuario y, cuando
responda, propón añadirla al documento de su capa. Así la siguiente sesión ya la
tiene.
