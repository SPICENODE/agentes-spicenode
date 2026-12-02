# ADR-002 · Configuración versionada por cliente y proyecto

Aceptado para el contrato y el resolutor de la
[issue #3](https://github.com/SPICENODE/agentes-spicenode/issues/3).

## Decisión

JSON permite un contrato compartido y una implementación en Python estándar.
`config/esquema.v1.json` define la forma de los documentos. La validación en
`scripts/configuracion.py` comprueba además pertenencia al catálogo, tipo entero
de la versión en el documento JSON, claves duplicadas, números no finitos,
ámbito de los archivos y compatibilidad entre capas. Un documento presente
que falle la validación impide producir una configuración efectiva.

| Origen | Ubicación o canal | Responsabilidad |
| --- | --- | --- |
| Paquete | `config/predeterminados.json` y `metodo/catalogo.json` | Idioma, detalle, preferencias de acciones y valores base de agentes y flujos. |
| Proyecto | `<raíz>/.spicenode.json` | Acuerdos compartidos por el equipo. |
| Usuario | `~/.spicenode/configuracion/proyectos/<id>.json` | Preferencias privadas de ese proyecto. El contexto de ejecución puede seleccionar otro almacén externo. |
| Ejecución | `--ejecucion ARCHIVO` | Ajustes temporales para una invocación. |
| Host y administración | `--politica-host ARCHIVO` y `--politica-admin ARCHIVO` | Restricciones que el invocador autorizado suministra por un canal separado. |

La identidad de proyecto se deriva con SHA-256 de la ruta absoluta canónica de
su raíz. En Windows se normaliza el caso de la ruta al calcular la identidad.
Dos rutas al mismo directorio canónico comparten preferencias y dos copias
del proyecto tienen perfiles distintos. Mover el proyecto cambia la identidad.
El almacén privado resuelto debe estar fuera de la raíz del proyecto y de
cualquier árbol con un marcador Git en sus ancestros. La configuración de un
proyecto no puede elegir el almacén, el archivo privado ni el origen de la
política. Los archivos de configuración deben ser regulares y no pueden ser
enlaces simbólicos. Los perfiles privados y las políticas admiten un único
enlace duro al archivo. El resolutor comprueba el tipo, la identidad y los
enlaces sobre el descriptor que usa para leer. `ruta-privada` comprueba
también los destinos existentes antes de recomendarlos. Los directorios
administrativos y privados deben estar bajo control de su propietario.

La política limita la configuración efectiva por intersección. La procedencia
conserva el origen de la última preferencia y las reglas aplicables que la
restringen. El invocador es responsable de controlar su canal de política:
puede elegir los archivos que entrega o exigirlos antes de invocar el
resolutor. Durante la ejecución, cada cliente conserva su sandbox, sus
aprobaciones y sus controles nativos. Los integradores deben aplicar también
el límite de proveedores a cualquier modelo heredado cuando `modelo` sea
`null`.

## Versiones y migración

La versión `1` es la primera versión del contrato. Los formatos previos
propios de cada cliente siguen gestionados por ese cliente. Al introducir
una versión incompatible, publica un esquema nuevo y una migración explícita
entre versiones soportadas. La migración debe generar una copia validada con
ruta elegida por el operador, conservar el original y describir cómo volver a
la versión anterior. Coordina la actualización de todas las capas usadas por
la ejecución. Actualmente cualquier versión distinta de `1` se rechaza, el
resolutor solo lee los archivos y la migración de versiones futuras queda
pendiente de su definición.

## Integración

La [guía de configuración](../config/README.md) permite usar el resolutor sin
editar los archivos generados. Los adaptadores e instaladores existentes
conservan su comportamiento. El consumo automático de la configuración al
activar agentes y la resolución real de proveedores, modelos y credenciales
corresponden a las integraciones posteriores. Las pruebas verifican el
contrato, la precedencia y la CLI con proyectos y credenciales de ejemplo.
