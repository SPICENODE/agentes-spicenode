# agentes-spicenode · Claude Code

**El método de trabajo de SPICENODE para Claude Code.**

> Guía de la versión para **Claude Code**. Para instalar el método en todas tus herramientas a la
> vez (OpenCode, Claude Code y Codex), sigue el [README principal](../README.md).

Cinco subagentes, once comandos, cuatro skills, un estilo de salida y una barra de
estado para que la IA trabaje con poco contexto, pocas vueltas y sin dejarte tirado
cuando se acaban los tokens.

```
/sp-inicio  →  examen del proyecto  →  documentación por capas  →  /sp-tarea SP-01  →  …
```

---

## Índice

1. [Requisitos](#requisitos)
2. [Instalación](#instalación)
3. [Primer uso: el examen del proyecto](#primer-uso-el-examen-del-proyecto)
4. [El día a día](#el-día-a-día)
5. [Subagentes, skills y estilo](#subagentes-skills-y-estilo)
6. [Barra de estado](#barra-de-estado)
7. [Actualizar y desinstalar](#actualizar-y-desinstalar)
8. [Problemas frecuentes](#problemas-frecuentes)
9. [Qué hay en esta carpeta](#qué-hay-en-esta-carpeta)

---

## Requisitos

- **Claude Code** reciente (`claude --version`; para actualizar, `claude update`).
- **Git** (los comandos usan `git status`, `git diff` y `git log`).

## Instalación

Hay dos formas. Elige **una**.

### Opción A · Instalador (recomendada)

Los comandos quedan como `/sp-inicio`, `/sp-tarea`… y además puedes activar la barra
de estado, el estilo SPICENODE y el bloqueo de comandos Git peligrosos.

```bash
git clone https://github.com/SPICENODE/agentes-spicenode.git
cd agentes-spicenode
```

| Sistema       | Para todos tus proyectos                                                  | Solo un proyecto                                                              |
| ------------- | ------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| Windows       | `powershell -ExecutionPolicy Bypass -File .\instalar.ps1 -Solo claude -Global -Ajustes` | `powershell -ExecutionPolicy Bypass -File .\instalar.ps1 -Solo claude -Proyecto C:\ruta -Ajustes` |
| Linux / macOS | `sh ./instalar.sh --solo claude --global --ajustes`                                     | `sh ./instalar.sh --solo claude ~/ruta --ajustes`                                           |

`-Ajustes` / `--ajustes` añade a tu `settings.json`:

- la **barra de estado** SPICENODE,
- el **estilo de salida** SPICENODE,
- el **bloqueo** de `git push --force`, `git push -f`, `git reset --hard` y `git clean -f`.

En Windows se mezcla con tu `settings.json` y guarda una copia (`settings.json.bak`).
En Linux/macOS, si ya tienes `settings.json`, deja el bloque listo en
`.claude/spicenode/ajustes-spicenode.json` para que lo copies tú.

### Opción B · Como plugin de Claude Code

Dentro de Claude Code:

```
/plugin marketplace add SPICENODE/agentes-spicenode
/plugin install spicenode@spicenode
```

Con el plugin, los comandos llevan prefijo: `/spicenode:sp-inicio`,
`/spicenode:sp-tarea`… La barra de estado no se instala con el plugin; si la quieres,
usa la opción A con `-Ajustes`.

### Comprueba que funciona

Reinicia Claude Code en tu proyecto y escribe `/sp`: deben aparecer los comandos.
Con `/agents` verás los cinco subagentes `spice-*`.

## Primer uso: el examen del proyecto

```
/sp-inicio Una web para que los alumnos reserven aulas de estudio
```

Claude te hace preguntas con opciones (herramienta de preguntas, hasta 4 por ronda) en
**10 bloques**: visión · usuarios · alcance · datos · tecnología · arquitectura ·
seguridad y calidad · equipo y Git · diseño · riesgos. Repregunta lo que quede vago,
te enseña un resumen y, cuando lo confirmas, genera:

```
CLAUDE.md                      ← importa AGENTS.md (Claude Code lo carga siempre)
AGENTS.md                      ← contexto corto común a todas las herramientas
docs/CONTEXT.md · docs/ARCHITECTURE.md · docs/GIT_WORKFLOW.md
docs/BACKLOG.md                ← historias SP-01, SP-02… con criterios
docs/decisiones/ADR-000-stack.md
prompts/00-contexto.md · prompts/NN-<modulo>.md
docs/AI_LOG.md · docs/RELEVO.md
```

Como el contexto vive en `AGENTS.md`, el mismo proyecto se puede trabajar también con
OpenCode o Codex sin repetir el examen.

El examen termina siempre con la **especificación completa** (`docs/INFORME.md` y una
por historia en `docs/specs/`). La revisas y decides si se implementa. Sin tu
aprobación no se programa.

## El día a día

| Comando                  | Para qué                                                       | Quién lo hace         |
| ------------------------ | -------------------------------------------------------------- | --------------------- |
| `/sp-inicio [idea]`      | Examen del proyecto y documentación por capas                  | Claude (conversación) |
| `/sp-spec SP-03`         | Especificar la historia y aprobarla antes de programar (SDD)   | Agente (conversación) |
| `/sp-rapida SP-03`       | Cambio sencillo de un lado, sin subagentes                     | Agente                |
| `/sp-tarea SP-03`        | Trabajar una historia cargando solo su contexto                | Claude + subagentes   |
| `/sp-buscar <qué>`       | Encontrar código: `ruta:línea`, sin volcar archivos            | `spice-explorador`    |
| `/sp-revisar`            | Revisión del diff: BLOCKER / MAJOR / MINOR / NIT + veredicto   | `spice-revisor`       |
| `/sp-pr #12`             | Rama, commits y PR (pide permiso antes del push)               | `spice-git`           |
| `/sp-registro`           | Añadir la sesión a `docs/AI_LOG.md`                            | `spice-cronista`      |
| `/sp-relevo`             | Cerrar antes de quedarte sin tokens y dejar el relevo escrito  | Claude                |
| `/sp-retomar`            | Continuar desde `docs/RELEVO.md`                               | Claude                |
| `/sp-breve [nivel]`      | Modo cavernícola: `lite`, `normal`, `ultra`, `off`             | Claude                |

## Subagentes, skills y estilo

| Subagente             | Qué hace                                                 | Herramientas                   |
| --------------------- | -------------------------------------------------------- | ------------------------------ |
| `spice-explorador`    | Localiza código y documentación (`ruta:línea`)           | Read, Grep, Glob, Bash         |
| `spice-implementador` | Implementa una tarea con ciclo prueba → código → prueba  | Todas                          |
| `spice-revisor`       | Revisa con severidades fijas y veredicto                 | Read, Grep, Glob, Bash         |
| `spice-git`           | Ramas, commits y PR con informe fijo                     | Read, Grep, Glob, Bash         |
| `spice-cronista`      | Registra la sesión con datos verificados                 | Read, Grep, Glob, Edit, Write, Bash |

**Skills**: `cavernicola` (respuestas mínimas), `contexto-por-capas`, `fragmentacion`
(presupuesto y relevo) y `examen-proyecto` (preguntas y plantillas). Claude las carga
cuando hacen falta; también puedes invocarlas con `/cavernicola`, etc.

**Estilo de salida SPICENODE**: convierte a Claude en el agente principal del método
(capas de contexto, delegación en subagentes, vigilancia del presupuesto y respuestas
breves). Actívalo con `/output-style SPICENODE` o con `-Ajustes`.

## Barra de estado

```
◆ SPICENODE · contexto 62% · relevo pendiente
```

- **contexto N %**: cuánto de la ventana de contexto llevas usada. Cambia a ámbar al
  50 % y a rojo al 75 %: son las zonas «cerrar» y «relevo» de la skill `fragmentacion`.
- **relevo pendiente**: hay trabajo a medias en `docs/RELEVO.md` → `/sp-retomar`.
- **/sp-inicio**: el proyecto aún no tiene `AGENTS.md`.

## Actualizar y desinstalar

**Actualizar** (descarga la última versión y reinstala):

```bash
cd agentes-spicenode
sh ./instalar.sh --solo claude --global --actualizar                                    # Linux / macOS
powershell -ExecutionPolicy Bypass -File .\instalar.ps1 -Solo claude -Global -Actualizar   # Windows
```

Con el plugin, desde la terminal:

```bash
claude plugin marketplace update spicenode
claude plugin update spicenode@spicenode
```

y reinicia Claude Code.

**Desinstalar**: añade `--desinstalar` / `-Desinstalar` al comando de instalación.
Borra solo los archivos del mod; si usaste `-Ajustes`, quita `statusLine` y
`outputStyle` de tu `settings.json`. Con el plugin: `claude plugin uninstall spicenode@spicenode`.

## Problemas frecuentes

**No aparecen los comandos `/sp-…`**: reinicia Claude Code. Con el plugin, recuerda el
prefijo `/spicenode:`.

**La barra de estado no se ve**: acepta la confianza de la carpeta al abrir Claude
Code (la barra no se muestra hasta entonces) y comprueba `statusLine` en `settings.json`.

**«No se puede ejecutar scripts» (Windows)**: usa el comando completo con
`powershell -ExecutionPolicy Bypass -File …`.

**Un comando falla al empezar**: `/sp-revisar`, `/sp-pr`, `/sp-registro` y
`/sp-retomar` leen el estado de Git; el proyecto tiene que ser un repositorio Git.

## Qué hay en esta carpeta

```
.claude-plugin/   plugin.json y marketplace.json (instalación como plugin)
agents/           5 subagentes spice-*.md
commands/         11 comandos sp-*.md
skills/           cavernicola, contexto-por-capas, fragmentacion, examen-proyecto
output-styles/    estilo SPICENODE
statusline/       barra de estado (sh y PowerShell)
instalar.ps1 · instalar.sh
```

Hecho por el equipo de **SPICENODE** (Proyecto Intermodular, 2026).
