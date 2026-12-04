---
name: sp-rapida
description: Versión ligera para tareas sencillas, sin subagentes ni documentación extra. Solo cuando el usuario escriba $sp-rapida. Uso: $sp-rapida SP-xx o tarea corta
---

Tarea sencilla: lo que el usuario escriba después de `$sp-rapida`

Estas reglas sustituyen, solo en esta tarea, a las del método sobre subagentes,
skills, capas, registro y revisión.

Úsala si la tarea toca una sola capa, no cambia arquitectura, datos existentes,
autenticación ni permisos, y cabe en unos 6 archivos. Si no, dilo y propón la
versión completa (`$sp-tarea`).

SDD también aquí: una historia `SP-xx` necesita su especificación `aprobada`. Un
cambio que no es historia: añádelo con `$sp-spec` antes de programar.

1. No lances subagentes ni cargues otras skills.
2. Lee `AGENTS.md` y, de `docs/BACKLOG.md`, solo la sección de la tarea (búscala por
   su ID, no abras el archivo entero). Del prompt del módulo, solo el contrato y los
   límites de esta tarea. No leas más documentación.
3. Localiza con búsqueda y lee como mucho los archivos que vayas a tocar y uno
   parecido de referencia. Filtra la salida de los comandos.
4. Implementa de una pasada, cubriendo los casos de error de cada criterio.
5. Verifica solo la capa tocada: si es backend no compiles el frontend, y viceversa.
   Una comprobación enfocada de los criterios, no una batería nueva.
6. Responde en 5 líneas como máximo: qué cambia, comprobado y pendiente. Sin revisor,
   sin `AI_LOG`; indícalo como pendiente.
