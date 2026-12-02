# ADR-003 · Roles estables y perfiles de agente por cliente

Aceptado para la [issue #4](https://github.com/SPICENODE/agentes-spicenode/issues/4).

## Identidades y resolución

El catálogo conserva IDs de rol estables como `spice-revisor`. Un rol identifica
una responsabilidad y apunta a una identidad de agente. Un agente propio tiene
un ID de configuración y puede elegir un nombre nativo distinto. Renombrarlo
afecta los perfiles, las referencias de delegación y los flujos compilados; la
asignación por ID permanece.

Las definiciones del paquete siguen siendo editables en `metodo/` para el
mantenimiento del producto. Los ajustes de los usuarios se resuelven desde capas
externas a los artefactos generados. El contrato de configuración v1 admite los
campos opcionales `roles` y `agentes.<id>.perfil` y sigue aceptando documentos
previos. Cada perfil se reemplaza como una unidad al sobrescribirlo. El modelo
sigue el contrato de configuración anterior. La selección real del proveedor y
del modelo se implementará en una integración posterior.

Los roles del paquete tienen asignación por defecto y los agentes pueden
desactivarse de forma individual. Para usar un conjunto reducido, desactiva
los flujos que dependan de roles sin agente o reasígnalos. El plan comprueba
esas dependencias, las referencias declaradas y los ciclos de delegación,
incluidos los que pasan por las instrucciones de cada flujo activo. Las
menciones informativas a un responsable se resuelven sin crear aristas de
delegación. El perfil propio solo enumera sus destinos declarados. Si el
flujo pide otro destino, el plan marca el paso como pendiente y lo registra
en `delegaciones_pendientes`.

El plan
indica si el cliente selecciona el agente en la sesión, ejecuta las reglas en
línea o delega a un subagente. En Claude Code y Codex los roles principales
del paquete tienen representación en línea y una asignación que los use
como subagente requiere un perfil nativo o una referencia existente. En
OpenCode, la selección por comando y la herramienta de delegación se
comprueban por separado. La herramienta admite perfiles de paquete con
modo `subagent` o `all` y la selección por comando conserva su modalidad.
Las
listas administrativas de agentes se aplican tanto al ID de
configuración como al nombre nativo y se comparan sin distinguir mayúsculas.

## Adaptación y límites

| Cliente | Artefacto y referencia | Controles emitidos |
| --- | --- | --- |
| OpenCode | Agente Markdown y selección por nombre desde los comandos. | Reglas `permissions` que deniegan acciones fuera de las capacidades declaradas conocidas. Las capacidades solicitadas conservan los permisos del cliente y sus políticas. |
| Claude Code | Agente Markdown y delegación por nombre. | Lista `tools` en perfiles propios y `disallowedTools` en los perfiles de paquete cuando el plan desactiva terminal o delegación. |
| Codex | Agente TOML y delegación por nombre. | `features.shell_tool = false` cuando el perfil o el plan desactiva el terminal. Las demás capacidades admitidas se incluyen como instrucciones del perfil. |

Los patrones del alcance de archivos y los destinos de delegación se incluyen
en las instrucciones. Los permisos efectivos y el confinamiento dependen del
cliente, el sandbox y las políticas del invocador. El plan omite expansiones
automáticas en los comandos cuando la configuración efectiva desactiva el
terminal. OpenCode evalúa sus expansiones de comandos antes de aplicar los
permisos del agente. Las capacidades sin adaptación declarada provocan un
error de planificación. Cuando una política obligatoria prohíbe publicar,
el plan excluye `sp-pr` e indica en las instrucciones que la autorización
conversacional no habilita la publicación. El integrador y el cliente de
destino siguen siendo responsables de aplicar la restricción real.

La referencia de un agente existente es un nombre nativo simple. El invocador
declara el inventario del cliente y el plan comprueba el nombre exacto y los
conflictos, incluidos los nombres de agentes del paquete que el plan emitiría.
La referencia se conserva como nombre en el plan,
sin leer, copiar ni modificar el perfil de origen. Sus permisos, disponibilidad,
instrucciones internas y dependencias siguen siendo responsabilidad del
cliente. La comprobación de ciclos cubre el grafo que el plan puede conocer.
No se inspeccionan perfiles personales ni se inicia ningún cliente.

## Entrega

`plan-agentes` emite por salida estándar un JSON con configuración efectiva,
procedencia, restricciones, asignaciones, flujos activos, referencias y
artefactos UTF-8 con SHA-256. El plan describe el conjunto que debe consumir
una instalación futura o un directorio de pruebas separado. El comando solo
lee archivos. Antes de materializar el resultado, revisa el contenido que
provenga del proyecto y comprueba el inventario y los controles en el cliente
de destino. Los artefactos del paquete se comprueban mediante el generador
existente y se actualizan por su propio flujo.

Referencias de formato:
[Agentes de OpenCode](https://opencode.ai/docs/agents/),
[comandos de OpenCode](https://opencode.ai/docs/commands/),
[subagentes de Claude Code](https://code.claude.com/docs/en/sub-agents) y
[subagentes de Codex](https://learn.chatgpt.com/docs/agent-configuration/subagents).
