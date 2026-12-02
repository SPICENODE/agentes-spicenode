# Contribución a agentes-spicenode

Estas instrucciones rigen el desarrollo de este repositorio. Las plantillas que
se distribuyen con el método se mantienen en `metodo/`.

## Flujo por issue

1. Lee las instrucciones aplicables y la issue de GitHub. Identifica su alcance,
   criterios de aceptación y verificaciones antes de cambiar archivos.
2. Crea una rama `codex/<issue>-<tema>` desde `develop`. Usa `develop` como base
   de integración y destino de todas las PR de este flujo.
3. Implementa el cambio mínimo, conserva el trabajo ajeno y ejecuta los controles
   pertinentes. Encarga una revisión independiente del diff final y resuelve los
   hallazgos antes de publicar.
4. Cuando el cambio cumpla los criterios, crea el commit, sube la rama de trabajo y
   abre una PR hacia `develop` con la issue, la validación y cualquier limitación.
5. Comprueba la revisión y los controles de CI. Fusiona la PR cuando se cumplan
   los requisitos y las protecciones de la rama. Verifica la integración en
   `develop`, confirma que la issue quedó cerrada o ciérrala si sigue abierta,
   y continúa con la siguiente issue.
6. Reserva `main` para un proceso de publicación autorizado por separado.
   Mantén `main` intacta durante este flujo y evita publicar versiones o
   etiquetas de release automáticamente.

El equipo de desarrollo utiliza los perfiles personales disponibles para
implementar y revisar. Su configuración pertenece al entorno de desarrollo
del usuario. Mantén esos perfiles y presets fuera del código y de los
artefactos distribuidos por este repositorio.

## Fuente y controles

- Edita `metodo/` para cambiar roles, comandos, skills o plantillas. Edita
  `scripts/adaptadores.py` y los perfiles de `scripts/adaptadores/` cuando
  cambie la adaptación a un cliente.
- Regenera desde la raíz con `python scripts/generar-versiones.py`. Conserva
  personalizaciones y archivos manuales, incluidos instaladores, manifiestos,
  tema, plugins y barra de estado.
- Comprueba la generación con `python scripts/generar-versiones.py --check`
  y ejecuta las pruebas con `python -B -m unittest discover -s tests`.
  Registra los resultados y cualquier comprobación pendiente en la PR.
