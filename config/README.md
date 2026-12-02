# Configuración de SPICENODE

La configuración usa documentos JSON UTF-8 de versión `1`. Consulta el
[esquema](esquema.v1.json) y los ejemplos de
[proyecto](ejemplos/proyecto.json), [usuario](ejemplos/usuario.json) y
[política](ejemplos/politica.json). El validador del resolutor también comprueba
los identificadores del catálogo y los límites de cada origen.

## Elegir cliente y consultar la configuración

Ejecuta estos comandos desde el repositorio de agentes con Python 3.11 o
posterior. Sustituye la ruta por la raíz del proyecto que vas a configurar.

```sh
python scripts/configuracion.py resolver --proyecto /ruta/al/proyecto --cliente codex
python scripts/configuracion.py ruta-privada --proyecto /ruta/al/proyecto
```

Guarda las preferencias compartidas en `.spicenode.json`, en la raíz del
proyecto. Para tus preferencias personales, crea el directorio y el archivo
indicado por `ruta-privada`. Conserva el archivo en un directorio local al que
solo tenga acceso tu cuenta. Si el destino existe, `ruta-privada` comprueba
que sea un archivo regular sin enlaces simbólicos ni duros antes de mostrarlo.
Para probar ajustes de una sesión, pasa
`--ejecucion /ruta/a/sesion.json` a `resolver`.

El resolutor aplica **paquete → proyecto → usuario → ejecución**. En cada capa,
los ajustes de `comun` se aplican antes de `clientes.<cliente>`. Omitir un
campo conserva el valor de la capa anterior. Al configurar un modelo, la
especificación completa sustituye a la anterior, incluida su referencia de
credencial. El valor explícito `null` para `modelo` delega la elección al
cliente, que deberá respetar las restricciones vigentes.

| Campo de preferencias | Valores |
| --- | --- |
| `idioma` | Código de 2–3 letras minúsculas, con región opcional en mayúsculas, como `es-ES`. |
| `detalle` | `lite`, `normal`, `ultra` u `off`. |
| `agentes` | ID del agente y ajustes `activo`, `modelo` y `perfil`. |
| `roles` | ID del rol y agente asignado, o `null` para anular la asignación. |
| `flujos` | ID de comando del catálogo y booleano de activación. |
| `politicas` | Preferencias booleanas de uso de terminal, delegación y publicación. La publicación sigue sujeta al flujo de autorizaciones. |

Las referencias opcionales de credencial tienen `tipo` y `nombre`. Para `env`,
usa el **nombre** de una variable de entorno, como `SPICENODE_TOKEN_EJEMPLO`.
Para `keychain`, usa el identificador de una entrada del llavero. Guarda
credenciales y material sensible en el entorno o en el gestor de secretos.
El informe de configuración solo contiene referencias y el resolutor no
lee el entorno para recuperar sus valores ni accede al llavero.

## Personalizar agentes y flujos

El ID de un rol como `spice-revisor` identifica la responsabilidad. En `roles`
puedes asignarlo a otro ID de agente o anular la asignación con `null`. Define
un perfil propio en `agentes.<id>.perfil` y usa `nombre` para renombrarlo en el
cliente sin cambiar sus asignaciones. Los perfiles de paquete admiten los
ajustes `activo` y `modelo`. Para cambiar sus instrucciones, define un perfil
propio y asígnalo a los roles que necesites.

El [ejemplo de perfil de proyecto](ejemplos/agentes-proyecto.json) muestra
instrucciones, un alcance relativo y la capacidad de lectura. Las capacidades
admitidas son `lectura`, `edicion`, `terminal` y `delegacion`. OpenCode admite
también `web`. Si omites la lista, el perfil solicita lectura. Declara las
identidades de destino en `delega` al solicitar delegación. Los patrones
`alcance` y el grafo de delegación orientan las instrucciones; el cliente
aplica los permisos reales. Un perfil privado puede ajustar el nombre o
contenido del agente sustituyendo su definición completa con la precedencia
habitual. Los flujos de un agente propio conservan los destinos declarados
en `delega` y dejan pendientes los pasos que requieren otro agente. Esos
roles aparecen en `delegaciones_pendientes`.

Compila y revisa el plan para tu cliente desde la raíz del paquete.

```sh
python scripts/configuracion.py plan-agentes --proyecto /ruta/al/proyecto --cliente codex
```

El resultado enumera las asignaciones, los flujos activos y las rutas
relativas que contendrían los archivos del cliente, junto con su contenido
y SHA-256. Puedes conservar el JSON en una ruta privada o usar su contenido
para preparar un entorno de prueba separado. Protege el plan si usa perfiles
privados, porque incluye su contenido. `plan-agentes` rechaza nombres en
conflicto, ciclos, capacidades no admitidas y flujos que requieren un agente
desactivado. Para usar un conjunto reducido, reasigna esos roles o desactiva
los flujos correspondientes. El plan indica el modo de cada flujo, omite instrucciones
generales del principal cuando su rol ya no usa el perfil de paquete y
deja pendientes los flujos que no entrega. Si la política obligatoria
prohíbe publicar, el plan excluye `sp-pr` y comunica la restricción en las
instrucciones que genera.

Para reutilizar un agente que tu cliente ya conoce, usa
[una referencia por nombre](ejemplos/agentes-referencia.json) y proporciona
un [inventario del cliente](ejemplos/inventario-host.json) con
`--inventario-host /ruta/administrada/inventario.json`. El inventario debe
estar fuera del proyecto y de su repositorio. La verificación contrasta ese
inventario declarativo y rechaza cualquier agente de salida cuyo nombre
ya figure en él. El plan deja la referencia por nombre y evita copiar
o sobrescribir el perfil original. Introduce los nombres canónicos exactos
de los agentes disponibles para delegación. Cuando exista una lista de
agentes permitidos, debe incluir tanto el ID de configuración como el nombre
nativo si son distintos.

Consulta la [decisión de arquitectura](../docs/ADR-003-perfiles-de-agentes.md)
para los formatos de los clientes y el límite de sus controles.

## Seleccionar un modelo y validar el plan

El [ejemplo de selección](ejemplos/modelos-proyecto.json) fija un modelo local
para OpenCode. El `id` es el identificador de modelo del cliente. Usa
`modelo: null` para heredar o configura `opciones` con `esfuerzo`,
`verbosidad` o `variante` según el formato nativo y las capacidades del modelo.
Una opción conocida que el cliente o el modelo no admitan produce un error.

El invocador puede aportar un
[inventario de modelos](ejemplos/inventario-modelos.json) con las selecciones
disponibles, el modelo heredado cuando se conoce y el estado de las
credenciales. Para elegir un modelo o sus opciones se requiere dicho
inventario. Las referencias especificadas en las preferencias deben coincidir
con las credenciales ya configuradas para el modelo en el cliente. Un
inventario puede declarar `disponible`, `ausente` o `no_requerida` en
`estado_credencial`. Declara `disponible: false` si la cuenta carece de
acceso al modelo. El resolutor no consulta a un proveedor ni lee valores de
credenciales.

```sh
python scripts/configuracion.py plan-agentes --proyecto /ruta/al/proyecto --cliente opencode --inventario-modelos /ruta/administrada/modelos.json
```

El campo `modelos` del plan distingue `solicitado`, `emitido` y `efectivo`.
Para informar del modelo real, suministra una
[observación del host](ejemplos/observacion-modelos.json) con
`--observacion-modelos /ruta/administrada/observacion.json`. La observación
es evidencia aportada por el invocador. Si falta, el estado del modelo efectivo
es `no_verificado`. Cuando un agente puede heredar modelos de varios
invocadores, `modelos_heredados_declarados` enumera los candidatos conocidos.
El plan valida las opciones con todos ellos y deja sin determinar la
coincidencia del modelo cuando la observación no identifica el contexto.
Carga ambos documentos desde una ubicación
administrada fuera del proyecto y de su repositorio.

Para declarar una `alternativa`, indica `proveedor`, `id`, `max_intentos: 1`
y una o más `condiciones` de `no_disponible`, `limite` o
`error_transitorio`. El invocador la autoriza con
`--autorizar-alternativa 'AGENTE=PROVEEDOR/ID@CONDICIONES'`. Escribe las
condiciones en orden alfabético y separadas por comas. La autorización se
refiere a ese destino y único intento. El plan conserva intacto el modelo
principal y reporta la alternativa sin ejecutarla.

Consulta la [decisión de arquitectura](../docs/ADR-004-modelos-y-proveedores.md)
para las opciones admitidas por cada cliente y el alcance de la validación.

## Restricciones suministradas por el host o el administrador

El invocador de confianza puede suministrar archivos de `tipo: "politica"` con
`--politica-host` y `--politica-admin`, desde fuera del proyecto y de su
repositorio contenedor. Selecciona esos archivos mediante una configuración
administrativa controlada por el invocador. Los archivos de política deben
ser regulares y tener un solo enlace. Las restricciones del host nativo
siguen vigentes durante la ejecución.

Los bloques aplicables de política se acumulan. Un `false` de cualquier
bloque en `acciones` prevalece. Las listas `agentes_permitidos`,
`flujos_permitidos` y `proveedores_permitidos` se intersectan. Una lista
ausente deja esa dimensión abierta para el resolutor. Una lista vacía la
restringe por completo. Las preferencias de agentes o flujos excluidos
quedan desactivadas y un proveedor explícitamente excluido provoca un error.

El resultado JSON contiene `configuracion`, `procedencia` por hoja y
`restricciones` con los límites resultantes y las fuentes de política
suministradas. Una hoja limitada conserva el origen de la preferencia y
enumera las restricciones aplicadas. El código de salida `2` señala un
documento inválido, una versión incompatible o una ruta inadmisible. El
diagnóstico señala el origen y el campo sin copiar valores de entrada.
Cuando una clave desconocida aparece en un diagnóstico estructural de JSON,
se muestra su posición dentro del objeto en vez de copiar su nombre.

El cliente o el integrador lee este resultado antes de ejecutar acciones y
verifica los permisos reales, el proveedor efectivo y las aprobaciones
aplicables. La CLI diagnostica los documentos que recibe. Ejecutarla sin las
políticas administrativas correspondientes produce un informe sin esas
restricciones y no acredita autorización.
