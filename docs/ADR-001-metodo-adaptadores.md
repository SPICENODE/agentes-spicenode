# ADR-001 · Fuente del método y adaptadores

Aceptado para la generación del repositorio. Implementación de la
[issue #2](https://github.com/SPICENODE/agentes-spicenode/issues/2).

## Decisión

| Capa | Responsabilidad |
| --- | --- |
| Método | `metodo/` describe qué hace cada rol, los pasos de cada flujo y las plantillas del proyecto. Los marcadores identifican puntos de adaptación. |
| Configuración | Cada cliente y su instalador conservan sus propios ajustes, proveedor, credenciales, tema y preferencias. Los perfiles de `scripts/adaptadores/` contienen solo ajustes de los artefactos distribuidos por SPICENODE. |
| Adaptación | `scripts/generar-versiones.py` valida el catálogo y renderiza los tres formatos con `scripts/adaptadores.py`. Los artefactos se versionan para que los instaladores sigan consumiendo las mismas rutas. |
| Ejecución | Cada cliente interpreta sus campos nativos, decide qué herramientas están habilitadas y aplica sus permisos y aprobaciones. Las instrucciones del método orientan al asistente durante la sesión. |

El generador se ejecuta en el repositorio de desarrollo. Los instaladores
siguen gestionando la instalación y las preferencias de cada cliente por sus
canales existentes. Los manifiestos, scripts de instalación, plugins, tema y
barra de estado se mantienen a mano.

## Capacidades y límites

| Cliente | Formato y controles emitidos | Ausencias y límites | Versión probada |
| --- | --- | --- | --- |
| OpenCode | Comandos `/sp-…`, agentes Markdown, menciones `@spice-…`, argumentos y consultas de contexto nativas. Conserva `mode`, `steps` y las reglas por rol, con `permissions` y `shell` de OpenCode 2.x. | El examen pasa a preguntas numeradas si el cliente carece de herramienta de preguntas. La interpretación efectiva de permisos y disponibilidad de herramientas la decide el cliente. | Sin verificar |
| Claude Code | Comandos `/sp-…`, agentes y estilo Markdown. Conserva las listas `tools` y `allowed-tools` existentes y el modelo heredado del cliente. El examen emite el import de `AGENTS.md` en `CLAUDE.md`. | El examen usa AskUserQuestion con hasta cuatro preguntas por llamada y ofrece preguntas numeradas si falta. Las listas de herramientas tienen la semántica de Claude Code. La autorización del usuario antes de publicar sigue explícita en el método. | Sin verificar |
| Codex | Skills `$sp-…` con `allow_implicit_invocation: false`, agentes TOML y bloque delimitado de `AGENTS.md`. Pide ejecutar las consultas de contexto con el terminal disponible. | Usa preguntas numeradas. El sandbox y las aprobaciones los configura Codex. Las instrucciones de cada rol orientan al asistente, y la ejecución depende de las herramientas disponibles en la sesión. | Sin verificar |

El generador exige las capacidades de invocación, delegación, argumentos y
consultas declaradas por cada perfil, y la política nativa o controles de
configuración cuando el formato previo los incluía. Si falta uno de esos campos,
informa del cliente y la capacidad antes de preparar escrituras. La ausencia de
la herramienta de preguntas tiene una alternativa conversacional. Si la sesión
carece de terminal o de un subagente, se debe informar de la limitación y dejar
pendiente la evidencia que dependa de esa capacidad, incluida la revisión
independiente. Las consultas nativas con `!` pueden expandirse antes de que el
asistente reciba el prompt. La expansión, sus errores y su autorización
corresponden al cliente.

Las pruebas de formatos y fixtures verifican el contenido emitido. Para
registrar una versión probada hace falta cargar y ejecutar los artefactos en
ese cliente y documentar el resultado.

## Compatibilidad con la versión anterior

- Los agentes mantienen sus identificadores y formatos de cliente. Los nueve
  comandos y los nombres y rutas de las plantillas se conservan.
- Los permisos de terminal de OpenCode usan `shell`, la acción documentada
  para [OpenCode 2.x](https://opencode.ai/docs/permissions/#configure).
  Los perfiles generados para 2.x son incompatibles con la acción `bash` de V1.
- `/sp-inicio` en OpenCode y Claude Code contempla preguntas numeradas cuando
  falta la herramienta de preguntas. Codex ya usaba ese recorrido; sus
  descripciones de las skills del método ahora muestran `$sp-inicio` y
  `$sp-breve` para invocarlas.
- La plantilla de `AI_LOG.md` indica el cliente que la distribuye. Las comillas
  YAML alrededor de descripciones que incluyen `: ` preservan el texto y su
  interpretación como un único escalar.

## Escritura y personalizaciones

`--check` lee entradas, salidas e inventario, y devuelve `0` si coinciden, `1`
si falta actualizar una salida y `2` si detecta un error o conflicto.

El inventario versionado guarda las huellas SHA-256 de las salidas exactas de
la última generación. El generador prepara todos los cambios antes de escribir.
Un archivo distinto tanto de su última versión generada como de la nueva
salida se trata como una personalización y se preserva. Si un archivo sin
entrada en el inventario coincide exactamente con la salida esperada, se
incorpora al inventario sin reescribirlo. Para integrar una personalización,
reconcilia su cambio con la fuente o guárdalo aparte y restaura la última
salida generada antes de volver a ejecutar. Los archivos ajenos al inventario
se conservan. Al retirar un artefacto, revisa su contenido y elimina
expresamente su entrada del inventario y, si procede, el archivo.
