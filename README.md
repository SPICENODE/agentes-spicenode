# agentes-spicenode

**El método de trabajo de SPICENODE, listo para usar en OpenCode.**

> **¿Usas otra herramienta?** Cada una tiene su rama con el mismo método adaptado:
>
> | Herramienta     | Rama                                                                     | Instalación                                                  |
> | --------------- | ------------------------------------------------------------------------ | ------------------------------------------------------------ |
> | **OpenCode**    | `main` (esta)                                                            | ver abajo                                                    |
> | **Claude Code** | [`claude`](https://github.com/SPICENODE/agentes-spicenode/tree/claude)   | `git clone -b claude https://github.com/SPICENODE/agentes-spicenode.git` |
> | **Codex**       | [`codex`](https://github.com/SPICENODE/agentes-spicenode/tree/codex)     | `git clone -b codex https://github.com/SPICENODE/agentes-spicenode.git`  |
>
> Todas generan el mismo `AGENTS.md` con `/sp-inicio` (`$sp-inicio` en Codex), así que
> en un mismo equipo cada persona puede usar la herramienta que prefiera.

Siete agentes, nueve comandos, cuatro skills, un tema de colores y un plugin de
interfaz que hacen que la IA trabaje con poco
contexto, pocas vueltas y sin dejarte tirado cuando se acaban los tokens. Lo
construimos para nuestro proyecto intermodular y lo compartimos para que cualquier
equipo de clase pueda usarlo en el suyo.

```
/sp-inicio  →  examen del proyecto  →  documentación por capas  →  /sp-tarea SP-01  →  …
```

---

## Índice

1. [Qué consigues](#qué-consigues)
2. [Requisitos](#requisitos)
3. [Instalación en 2 minutos](#instalación-en-2-minutos)
4. [Primer uso: el examen del proyecto](#primer-uso-el-examen-del-proyecto)
5. [El día a día](#el-día-a-día)
6. [Los agentes](#los-agentes)
7. [Las skills](#las-skills)
8. [Tema e interfaz SPICENODE](#tema-e-interfaz-spicenode)
9. [Cómo ahorra tokens](#cómo-ahorra-tokens)
10. [Elegir proveedor y modelo](#elegir-proveedor-y-modelo)
11. [Actualizar y desinstalar](#actualizar-y-desinstalar)
12. [Problemas frecuentes](#problemas-frecuentes)
13. [Qué hay en este repositorio](#qué-hay-en-este-repositorio)

---

## Qué consigues

- **La IA conoce tu proyecto antes de programar.** `/sp-inicio` te hace un examen
  por bloques (visión, usuarios, alcance, datos, stack, arquitectura, seguridad,
  equipo…) y genera la documentación que leerán los agentes.
- **Gasta menos tokens.** Cada agente carga solo la capa de documentación que
  necesita y responde en formato corto y fijo.
- **No te deja a medias.** Si se acaba el presupuesto, cierra lo empezado y deja un
  relevo escrito. La siguiente sesión, con otra herramienta o con otra persona,
  continúa con `/sp-retomar`.
- **Trabajo trazable.** Revisión con severidades, Git con plantillas fijas y un
  registro de cada sesión en `docs/AI_LOG.md`.

## Requisitos

- **OpenCode 2.x.** Compruébalo con `opencode --version`. Si tienes una versión
  anterior: `opencode upgrade`.
- **Git** (los comandos usan `git status`, `git diff` y `git log`).
- Cualquier proveedor o modelo configurado en OpenCode (OpenAI, Anthropic, Google,
  los modelos gratuitos de OpenCode…). Ver [Elegir proveedor y modelo](#elegir-proveedor-y-modelo).

## Instalación en 2 minutos

### 1. Descarga el repositorio

```bash
git clone https://github.com/SPICENODE/agentes-spicenode.git
cd agentes-spicenode
```

### 2. Instálalo

Elige **una** de las dos opciones.

**Opción A · Para todos tus proyectos (recomendada)**

| Sistema         | Comando                                                        |
| --------------- | -------------------------------------------------------------- |
| Windows         | `powershell -ExecutionPolicy Bypass -File .\instalar.ps1 -Global -Tema` |
| Linux / macOS   | `sh ./instalar.sh --global --tema`                                    |

`-Tema` / `--tema` deja activado el tema de colores SPICENODE. Si prefieres conservar
tu tema actual, quita esa opción: podrás elegirlo cuando quieras con `/themes`.

**Opción B · Solo en un proyecto** (se guarda en `<proyecto>/.opencode/` y puedes
subirlo al repositorio para que todo el equipo lo tenga)

| Sistema         | Comando                                                                       |
| --------------- | ----------------------------------------------------------------------------- |
| Windows         | `powershell -ExecutionPolicy Bypass -File .\instalar.ps1 -Proyecto C:\ruta\a\tu\proyecto` |
| Linux / macOS   | `sh ./instalar.sh ~/ruta/a/tu/proyecto`                                       |

Al terminar verás:

```
  SPICENODE instalado en ...
  7 agentes | 9 comandos | 4 skills | tema | plugin de interfaz
  Tema: spicenode activado en ...

  Siguiente paso: abre OpenCode en tu proyecto y escribe  /sp-inicio
```

### 3. Comprueba que funciona

Abre OpenCode en tu proyecto y escribe `/sp`: deben aparecer los comandos
`/sp-inicio`, `/sp-tarea`… y en el selector de agentes aparecerá **spice** como
agente principal.

> ¿Prefieres hacerlo a mano? Copia las carpetas `agents`, `commands` y `skills` de
> `.opencode/` en `~/.config/opencode/` (global) o en `<proyecto>/.opencode/`.

## Primer uso: el examen del proyecto

En la carpeta de tu proyecto (vacía o con código), abre OpenCode y escribe:

```
/sp-inicio Una web para que los alumnos reserven aulas de estudio
```

El agente **entrevistador**:

1. Mira por encima lo que ya existe para no preguntarte lo que ya está escrito.
2. Te hace preguntas en rondas de 3 a 6, con opciones para elegir, en **10 bloques**:
   visión · usuarios · alcance · datos · tecnología · arquitectura · seguridad y
   calidad · equipo y Git · diseño · riesgos.
3. Repregunta lo que quede vago y marca como «provisional» lo que todavía no sepáis.
4. Te enseña un resumen y espera tu confirmación.
5. Genera la documentación por capas:

```
AGENTS.md                      ← lo único que se carga siempre (corto)
docs/CONTEXT.md                ← visión, usuarios, alcance, riesgos
docs/ARCHITECTURE.md           ← estructura, capas, API, límites
docs/GIT_WORKFLOW.md           ← ramas, commits, PR
docs/BACKLOG.md                ← historias SP-01, SP-02… con criterios
docs/decisiones/ADR-000-stack.md
prompts/00-contexto.md         ← contexto común de cada tarea
prompts/NN-<modulo>.md         ← un prompt por módulo
docs/AI_LOG.md                 ← registro de sesiones
docs/RELEVO.md                 ← relevo entre sesiones
```

Dedícale 15 minutos con calma: cuanto mejor sea el examen, menos tokens gastaréis
durante todo el proyecto. Subid estos archivos al repositorio para que todo el
equipo (y su IA) trabaje con el mismo contexto.

## El día a día

| Comando                  | Para qué                                                         | Agente                |
| ------------------------ | ---------------------------------------------------------------- | --------------------- |
| `/sp-inicio [idea]`      | Examen del proyecto y documentación por capas                    | spice-entrevistador   |
| `/sp-tarea SP-03`        | Trabajar una historia cargando solo su contexto                  | spice                 |
| `/sp-buscar <qué>`       | Encontrar código: devuelve `ruta:línea`, no archivos enteros     | spice-explorador      |
| `/sp-revisar`            | Revisión del diff: BLOCKER / MAJOR / MINOR / NIT + veredicto     | spice-revisor         |
| `/sp-pr #12`             | Rama, commits y pull request (pide permiso antes del push)       | spice-git             |
| `/sp-registro`           | Añadir la sesión a `docs/AI_LOG.md`                              | spice-cronista        |
| `/sp-relevo`             | Cerrar antes de quedarte sin tokens y dejar el relevo escrito    | spice                 |
| `/sp-retomar`            | Continuar desde `docs/RELEVO.md`                                 | spice                 |
| `/sp-breve [lite\|normal\|ultra\|off]` | Respuestas mínimas para el resto de la sesión      | spice                 |

**Un ciclo típico**

```
/sp-tarea SP-03        # el agente repite la tarea, implementa y prueba
/sp-revisar            # revisión independiente del diff
/sp-pr #12             # rama + commits + PR (tú autorizas el push)
/sp-registro           # queda constancia en AI_LOG
```

¿Se acaba el plan a mitad? `/sp-relevo` ahora y `/sp-retomar` mañana (o en otra
herramienta).

## Los agentes

| Agente                | Tipo       | Qué hace                                                  | Puede editar |
| --------------------- | ---------- | --------------------------------------------------------- | ------------ |
| `spice`               | principal  | Trabaja la tarea por capas, delega y vigila el presupuesto | Sí           |
| `spice-entrevistador` | principal  | Examen inicial y generación de la documentación           | Sí           |
| `spice-explorador`    | subagente  | Localiza código y documentación (`ruta:línea`)            | No           |
| `spice-implementador` | subagente  | Implementa una tarea con ciclo prueba → código → prueba   | Sí           |
| `spice-revisor`       | subagente  | Revisa con severidades fijas y veredicto                  | No           |
| `spice-git`           | subagente  | Ramas, commits y PR con informe fijo                      | No           |
| `spice-cronista`      | subagente  | Registra la sesión con datos verificados                  | Solo docs    |

Puedes llamar a cualquier subagente directamente escribiendo `@spice-revisor …` en
el chat.

**Seguridad incluida**: ningún agente puede hacer `git push --force`,
`git reset --hard` ni `git clean -f`. El push y la PR siempre piden tu permiso.

## Las skills

| Skill                | Qué aporta                                                              |
| -------------------- | ----------------------------------------------------------------------- |
| `cavernicola`        | Respuestas mínimas en tres niveles sin tocar código, comandos ni avisos |
| `contexto-por-capas` | Qué leer y en qué orden para no explorar a ciegas                       |
| `fragmentacion`      | Partir el trabajo según el presupuesto y protocolo de relevo            |
| `examen-proyecto`    | Banco de preguntas en 10 bloques y plantillas de la documentación       |

Los agentes las cargan solos cuando hacen falta. También puedes pedirlas en el chat
con `@cavernicola`, `@fragmentacion`…

## Tema e interfaz SPICENODE

El mod también cambia el aspecto de OpenCode para que se vea que trabajas con el
método:

| Qué                        | Dónde                         | Qué hace                                                       |
| -------------------------- | ----------------------------- | -------------------------------------------------------------- |
| Tema **spicenode**         | `themes/spicenode.json`       | Colores de SPICENODE: rojo de marca, fondos casi negros, modo claro y oscuro |
| Marca en el pie            | plugin `spicenode`            | `◆ SPICENODE` abajo, con avisos «relevo pendiente» o «/sp-inicio» |
| Aviso al arrancar          | plugin `spicenode`            | Te dice si el proyecto está sin preparar o si hay un relevo pendiente |
| Paleta de comandos (Ctrl+P) | plugin `spicenode`           | «SPICENODE: chuleta de comandos» y «SPICENODE: ver relevo pendiente» |

**Cambiar de tema**: escribe `/themes` en OpenCode y elige `spicenode` (o vuelve al
que tenías). El tema se guarda en `~/.config/opencode/cli.json`.

El plugin no necesita instalar nada más: OpenCode lo carga directamente desde
`plugins/spicenode/`.

## Cómo ahorra tokens

| Técnica                        | Dónde está                         | Efecto                                                  |
| ------------------------------ | ---------------------------------- | ------------------------------------------------------- |
| Examen inicial                 | `/sp-inicio`                       | La IA no tiene que deducir el proyecto en cada sesión   |
| Contexto por capas             | skill `contexto-por-capas`         | Se carga `AGENTS.md` y la tarea, no el repositorio      |
| Contexto estable               | documentos de las capas 1–2        | Al no cambiar entre turnos, el proveedor los cachea     |
| Explorador barato              | `spice-explorador`, `/sp-buscar`   | Devuelve rutas y líneas en lugar de archivos            |
| Salidas con plantilla          | revisor, git, cronista             | Informes cortos y siempre iguales                       |
| Modo cavernícola               | skill `cavernicola`, `/sp-breve`   | Menos tokens de salida en cada respuesta                |
| `git diff --stat` primero      | `/sp-revisar`                      | Solo se leen los archivos que importan                  |
| Una tarea por sesión           | `/sp-tarea`                        | El historial no arrastra trabajo ajeno                  |
| Fragmentación y relevo         | skill `fragmentacion`, `/sp-relevo`| Nunca se pierde una sesión a medias                     |

En nuestra sesión real de la issue #164, el contexto inicial por capas ocupó unos
**10,8 k tokens** frente a los ~252 k de toda la documentación, y el **97 %** de los
tokens procesados se sirvió desde caché.

## Elegir proveedor y modelo

El mod no depende de ningún proveedor: los agentes, comandos y skills son archivos de
OpenCode y funcionan con cualquier modelo que tengas conectado.

| Proveedor                         | Cómo conectarlo en OpenCode                                    |
| --------------------------------- | -------------------------------------------------------------- |
| Modelos gratuitos de OpenCode     | Vienen de serie: elígelos con `opencode models`                |
| OpenAI                            | `opencode auth` y elige OpenAI                                 |
| Anthropic                         | `opencode auth` y elige Anthropic (clave de API)               |
| Google, OpenRouter, locales…      | `opencode auth` o la sección `providers` de `opencode.json`    |

Por defecto, todos los agentes usan el modelo que tengas seleccionado. Para ahorrar,
puedes poner un modelo pequeño o gratuito en los agentes mecánicos (explorador, git,
cronista) y dejar el bueno para `spice` y el implementador.

1. Mira los modelos disponibles: `opencode models`
2. Abre el agente instalado, por ejemplo `~/.config/opencode/agents/spice-explorador.md`
3. Añade una línea `model:` en la cabecera:

```yaml
---
description: Localiza código y documentación...
mode: subagent
model: proveedor/modelo
---
```

## Actualizar y desinstalar

**Actualizar** (un solo comando: descarga la última versión y reinstala):

```bash
cd agentes-spicenode
sh ./instalar.sh --global --actualizar                                   # Linux / macOS
powershell -ExecutionPolicy Bypass -File .\instalar.ps1 -Global -Actualizar   # Windows
```

Usa la misma opción que en la instalación (`--global` o la ruta del proyecto) y añade
`--tema` / `-Tema` si quieres reactivar el tema. Después cierra y vuelve a abrir
OpenCode. Si personalizaste algún agente instalado (por ejemplo su `model:`), anótalo
antes: la actualización sustituye los archivos del mod.

**Desinstalar**: añade `--desinstalar` (Linux/macOS) o `-Desinstalar` (Windows) al
mismo comando. Solo se borran los archivos del mod (`spice*`, `sp-*`, sus cuatro
skills, el tema y el plugin); tu documentación del proyecto no se toca. Si tenías el
tema activado, elige otro con `/themes`.

## Problemas frecuentes

**No aparecen los comandos `/sp-…`**
Cierra y vuelve a abrir OpenCode. Si sigue igual, reinicia el servicio en segundo
plano: `opencode service restart`.

**«No se puede ejecutar scripts en este sistema» (Windows)**
Usa el comando completo con `powershell -ExecutionPolicy Bypass -File …` como en la
tabla de instalación.

**No veo `◆ SPICENODE` en el pie de la pantalla**
Cierra OpenCode por completo y ejecuta `opencode service restart`. Comprueba con
`opencode plugin list` que aparece `spicenode`.

**El agente pide permiso para cada comando de Git**
Es intencionado en `spice-git` y `spice-revisor`: solo los comandos de lectura
(`status`, `diff`, `log`) van sin preguntar.

**El examen pregunta cosas que ya están en el repositorio**
Responde «ya está en X» y seguirá adelante. Cuanta más documentación tenga el
proyecto antes de `/sp-inicio`, menos preguntará.

**Quiero cambiar una regla del método**
Edita el agente o la skill instalados (archivos Markdown). Si lo instalaste por
proyecto, súbelo al repositorio y todo el equipo tendrá el cambio.

## Qué hay en este repositorio

```
.opencode/
  agents/      7 agentes (spice*.md)
  commands/    9 comandos (sp-*.md)
  themes/
    spicenode.json                 tema de colores (claro y oscuro)
  plugins/
    spicenode/
      server.ts                    registro del plugin
      tui.tsx                      marca en el pie, avisos y paleta de comandos
  skills/
    cavernicola/
    contexto-por-capas/
    fragmentacion/
    examen-proyecto/
      references/preguntas.md      banco de preguntas (10 bloques)
      references/plantillas/       plantillas de la documentación por capas
instalar.ps1   instalador para Windows
instalar.sh    instalador para Linux y macOS
```

Hecho por el equipo de **SPICENODE** (Proyecto Intermodular, 2026).
