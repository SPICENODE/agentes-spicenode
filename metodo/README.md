# Fuente del método SPICENODE

`catalogo.json` identifica los roles, los comandos que los usan y las referencias
de cada skill. Los cuerpos Markdown están en `roles/`, `comandos/` y `skills/`.
Las plantillas del examen se mantienen junto a esa skill.

## Marcadores

| Marcador | Intención |
| --- | --- |
| `{{comando:sp-tarea}}` | Invocar un comando del catálogo |
| `{{rol:spice-revisor}}` | Referirse a un rol delegado del catálogo |
| `{{argumentos}}` | Recibir el argumento del comando actual |
| `{{consulta:estado}}` | Obtener un dato de contexto del repositorio |
| `{{preguntas}}`, `{{alternativa-preguntas}}` | Presentar preguntas con el mecanismo disponible |
| `{{cliente}}` | Identificar al cliente en el registro |
| `{{introduccion}}` | Presentar al agente principal cuando se publica como agente o estilo |
| `{{plantillas-instrucciones}}` | Mostrar las plantillas de instrucciones que corresponden al cliente |

Las descripciones y los textos de uso admiten `{{comando:...}}` y `{{cliente}}`
como marcadores de una sola línea.

Las consultas permitidas son `inicio`, `estado`, `diff`, `ultimos-cinco` y
`ultimos-tres`. Cada una tiene una implementación de solo lectura en los
adaptadores. Los permisos, los formatos de invocación y las políticas del
cliente se adaptan en `scripts/`. Consulta
[la decisión de arquitectura](../docs/ADR-001-metodo-adaptadores.md).
