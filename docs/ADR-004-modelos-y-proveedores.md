# ADR-004 · Modelos y proveedores en el plan por cliente

Aceptado para la [issue #5](https://github.com/SPICENODE/agentes-spicenode/issues/5).

## Decisión

El plan valida el modelo contra un inventario proporcionado por el invocador
y compila una selección que el cliente puede representar. La configuración
`modelo: null` conserva la herencia. La selección explícita identifica el
proveedor y el modelo, y las opciones requieren que el inventario del modelo
las declare. El plan rechaza opciones que el adaptador no puede emitir.
Los perfiles externos por referencia y los roles en línea de Claude Code y
Codex conservan el modelo del cliente. Para personalizarlo en un agente,
asigna al rol un perfil nativo propio.

| Cliente | Selección nativa | Opciones admitidas |
| --- | --- | --- |
| OpenCode | `model: proveedor/id`, incluido un proveedor local que el cliente tenga configurado. | `variante` añade `#variante` al modelo explícito. El cliente define qué cambia la variante. |
| Claude Code | `model: id` con el proveedor declarado para la sesión. | `esfuerzo` se emite como `effort` dentro de los niveles permitidos por el modelo y Claude Code. |
| Codex | `model = "id"` con el proveedor declarado para la sesión. | `esfuerzo` y `verbosidad` se emiten como `model_reasoning_effort` y `model_verbosity`. |

El adaptador no configura servidores, destinos, claves ni proveedores
del host. Las opciones de OpenCode que el formato conserva pero no aplica
en peticiones, como los overlays personalizados, quedan fuera del contrato.
Para heredar con opciones en Claude Code o Codex, indica solo `opciones`.
El plan usa el grafo de invocaciones para considerar la llamada directa y
la herencia de los agentes que pueden delegar en el perfil. Una opción
heredada requiere compatibilidad en todos los contextos posibles. Si el
inventario deja alguno sin determinar, el plan rechaza la opción.

## Inventario, políticas y observación

El inventario indica el modelo heredado, modelos disponibles, opciones,
procedencia local o remota y estado de acceso y credenciales. Para un perfil
externo, el invocador puede declarar el modelo que el cliente ya le asigna.
Bajo una lista obligatoria de proveedores, la herencia requiere un modelo
declarado y permitido. Las credenciales se gestionan en el cliente mediante
su configuración o referencias seguras. El plan contrasta referencias y
estados declarados sin leer variables, llaveros ni secretos.

`modelos` distingue lo solicitado, lo emitido y lo observado. Una observación
de ejecución aportada por el host permite mostrar su modelo efectivo y
señalar discrepancias. Su procedencia queda visible y nunca concede permisos
ni modifica el artefacto. El inventario por sí solo conserva el estado `no_verificado`. Si hay varios
invocadores posibles, el plan conserva el modelo observado sin atribuirlo a
uno de ellos. Las pruebas son estáticas y el cliente conserva la decisión
efectiva, que puede depender de sus ajustes, parámetros de ejecución y
sustituciones nativas. La observación permite detectar una sustitución.

## Alternativa

Una selección admite una alternativa con un único intento y condiciones
específicas. El invocador debe autorizar explícitamente el agente, proveedor,
modelo y conjunto de condiciones de esa alternativa. Las políticas y los
controles de acceso se aplican a ambas selecciones. Si la principal resulta
desconocida o inaccesible, el plan devuelve un error y conserva la selección
solicitada. El plan entrega campos nativos para una posible ejecución
posterior de la alternativa. La activación, la comprobación de la condición
real y la autorización antes de transmitir datos corresponden al cliente o
integrador.

Referencias de formato:
[Agentes de OpenCode](https://opencode.ai/docs/agents/#model),
[variantes de OpenCode](https://opencode.ai/docs/models/#variants),
[proveedores locales de OpenCode](https://opencode.ai/docs/providers/#ollama),
[subagentes de Claude Code](https://code.claude.com/docs/en/sub-agents#frontmatter-reference),
[subagentes de Codex](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agent-file-schema)
y [referencia de configuración de Codex](https://developers.openai.com/codex/config-reference).
