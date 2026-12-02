---
name: examen-proyecto
description: Examen exhaustivo de un proyecto nuevo o existente para generar la documentación por capas del método SPICENODE. Úsala con /sp-inicio o cuando el proyecto no tenga AGENTS.md.
---

# Examen de proyecto

Objetivo: que la IA conozca el proyecto mejor que nadie antes de programar. Un
examen de 15 minutos evita semanas de tokens gastados en explorar, suponer y rehacer.

## Procedimiento

1. **Lectura previa (barata).** Si hay repositorio, mira solo: lista de archivos,
   README, manifiesto de dependencias (`package.json`, `pyproject.toml`, `pom.xml`…)
   y estructura de carpetas. Anota lo que ya sabes para no preguntarlo.
2. **Examen por bloques.** Recorre los bloques de `references/preguntas.md` en orden.
   - Usa la herramienta AskUserQuestion (hasta 4 preguntas por llamada): 3–6 preguntas por ronda, con opciones cuando
     haya respuestas típicas y siempre con opción libre. Si no está disponible, envía un único mensaje con las preguntas numeradas por ronda.
   - Salta lo que ya sabes por la lectura previa o lo que no aplica.
   - Profundiza donde haya dudas: una respuesta vaga se repregunta con opciones.
   - Si el usuario no lo sabe, propone una opción razonable y márcala como
     «decisión provisional».
3. **Resumen.** Una pantalla: objetivo, usuarios, alcance MVP, fuera de alcance,
   stack, arquitectura, datos, seguridad, calidad, equipo y flujo. Pide confirmación.
4. **Generación.** Crea los documentos con las plantillas de `references/plantillas/`:

| Plantilla            | Destino                          |
| -------------------- | -------------------------------- |
| `AGENTS.plantilla.md` | `AGENTS.md`                     |
| `CLAUDE.plantilla.md` | `CLAUDE.md` (importa `AGENTS.md`) |
| `CONTEXT.md`         | `docs/CONTEXT.md`                |
| `ARCHITECTURE.md`    | `docs/ARCHITECTURE.md`           |
| `BACKLOG.md`         | `docs/BACKLOG.md`                |
| `GIT_WORKFLOW.md`    | `docs/GIT_WORKFLOW.md`           |
| `ADR-000.md`         | `docs/decisiones/ADR-000-stack.md` |
| `00-contexto.md`     | `prompts/00-contexto.md`         |
| `prompt-modulo.md`   | `prompts/<NN>-<modulo>.md` (uno por módulo principal) |
| `AI_LOG.md`          | `docs/AI_LOG.md`                 |
| `RELEVO.md`          | `docs/RELEVO.md`                 |

   Reglas de generación:
   - `AGENTS.md` debe caber en ~60 líneas: es la capa que se carga siempre.
   - Límites y criterios con números, no con adjetivos («máx. 10 MB», no «archivos pequeños»).
   - Historias del backlog con ID `SP-01`, `SP-02`… y criterios de aceptación verificables.
   - Las decisiones provisionales se marcan como tales.
   - No sobrescribas archivos existentes sin preguntar.
   - Si `AGENTS.md` solo contiene el bloque entre `<!-- spicenode:inicio -->` y
     `<!-- spicenode:fin -->`, trátalo como vacío: escribe el contenido del proyecto
     encima y conserva ese bloque intacto al final.
5. **Cierre.** Lista de archivos creados y el primer paso: `/sp-tarea SP-01`.
