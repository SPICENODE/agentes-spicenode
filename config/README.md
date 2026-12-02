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
| `agentes` | ID del catálogo y ajustes `activo` y `modelo`. |
| `flujos` | ID de comando del catálogo y booleano de activación. |
| `politicas` | Preferencias booleanas de uso de terminal, delegación y publicación. La publicación sigue sujeta al flujo de autorizaciones. |

Las referencias opcionales de credencial tienen `tipo` y `nombre`. Para `env`,
usa el **nombre** de una variable de entorno, como `SPICENODE_TOKEN_EJEMPLO`.
Para `keychain`, usa el identificador de una entrada del llavero. Guarda
credenciales y material sensible en el entorno o en el gestor de secretos.
El informe de configuración solo contiene referencias y el resolutor no
lee el entorno para recuperar sus valores ni accede al llavero.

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
