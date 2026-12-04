# agentes-spicenode · Codex

**El método de trabajo de SPICENODE para Codex.**

> Guía de la versión para **Codex**. Para instalar el método en todas tus herramientas a la
> vez (OpenCode, Claude Code y Codex), sigue el [README principal](../README.md).

Quince skills, cinco subagentes y las reglas del método en `AGENTS.md` para que Codex
trabaje con poco contexto, pocas vueltas y sin dejarte tirado cuando se acaba el
límite del plan.

```
$sp-inicio  →  examen del proyecto  →  documentación por capas  →  $sp-tarea SP-01  →  …
```

---

## Índice

1. [Requisitos](#requisitos)
2. [Instalación](#instalación)
3. [Primer uso: el examen del proyecto](#primer-uso-el-examen-del-proyecto)
4. [El día a día](#el-día-a-día)
5. [Subagentes y skills](#subagentes-y-skills)
6. [Vigilar el límite del plan](#vigilar-el-límite-del-plan)
7. [Actualizar y desinstalar](#actualizar-y-desinstalar)
8. [Problemas frecuentes](#problemas-frecuentes)
9. [Qué hay en esta carpeta](#qué-hay-en-esta-carpeta)

---

## Requisitos

- **Codex CLI** reciente (`codex --version`; para actualizar, `codex update`).
- **Git**.

## Instalación

```bash
git clone https://github.com/SPICENODE/agentes-spicenode.git
cd agentes-spicenode
```

| Sistema       | Para todos tus proyectos (recomendado)                              | Solo un proyecto                                                          |
| ------------- | ------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| Windows       | `powershell -ExecutionPolicy Bypass -File .\instalar.ps1 -Solo codex -Global`   | `powershell -ExecutionPolicy Bypass -File .\instalar.ps1 -Solo codex -Proyecto C:\ruta` |
| Linux / macOS | `sh ./instalar.sh --solo codex --global`                                         | `sh ./instalar.sh --solo codex ~/ruta`                                                 |

Qué instala y dónde:

| Pieza                     | Global                         | Proyecto                     |
| ------------------------- | ------------------------------ | ---------------------------- |
| 15 skills                 | `~/.agents/skills/`            | `<proyecto>/.agents/skills/` |
| 5 subagentes (`.toml`)    | `~/.codex/agents/`             | `<proyecto>/.codex/agents/`  |
| Reglas del método         | bloque en `~/.codex/AGENTS.md` | bloque en `<proyecto>/AGENTS.md` |

El bloque de `AGENTS.md` va entre `<!-- spicenode:inicio -->` y
`<!-- spicenode:fin -->`: lo que ya tuvieras en ese archivo no se toca, y reinstalar o
desinstalar solo cambia ese bloque.

**Comprueba que funciona**: abre Codex en tu proyecto y escribe `$sp`: deben aparecer
las skills `sp-inicio`, `sp-tarea`… (también en `/skills`).

## Primer uso: el examen del proyecto

```
$sp-inicio Una web para que los alumnos reserven aulas de estudio
```

Codex te hace preguntas numeradas en **10 bloques**: visión · usuarios · alcance ·
datos · tecnología · arquitectura · seguridad y calidad · equipo y Git · diseño ·
riesgos. Repregunta lo vago, te enseña un resumen y, cuando lo confirmas, genera:

```
AGENTS.md                      ← Codex lo lee en cada sesión
docs/CONTEXT.md · docs/ARCHITECTURE.md · docs/GIT_WORKFLOW.md
docs/BACKLOG.md                ← historias SP-01, SP-02… con criterios
docs/decisiones/ADR-000-stack.md
prompts/00-contexto.md · prompts/NN-<modulo>.md
docs/AI_LOG.md · docs/RELEVO.md
```

Si después alguien del equipo usa OpenCode o Claude Code, el proyecto ya está
preparado: todas las versiones leen el mismo `AGENTS.md`.

El examen termina siempre con la **especificación completa** (`docs/INFORME.md` y una
por historia en `docs/specs/`). La revisas y decides si se implementa. Sin tu
aprobación no se programa.

## El día a día

| Skill                    | Para qué                                                       |
| ------------------------ | -------------------------------------------------------------- |
| `$sp-inicio [idea]`      | Examen del proyecto y documentación por capas                  |
| `$sp-spec SP-03`         | Especificar la historia y aprobarla antes de programar (SDD)   |
| `$sp-rapida SP-03`       | Cambio sencillo de un lado, sin subagentes                     |
| `$sp-tarea SP-03`        | Trabajar una historia cargando solo su contexto                |
| `$sp-buscar <qué>`       | Encontrar código: `ruta:línea`, sin volcar archivos            |
| `$sp-revisar`            | Revisión del diff: BLOCKER / MAJOR / MINOR / NIT + veredicto   |
| `$sp-pr #12`             | Rama, commits y PR (pide permiso antes del push)               |
| `$sp-registro`           | Añadir la sesión a `docs/AI_LOG.md`                            |
| `$sp-relevo`             | Cerrar antes de quedarte sin límite y dejar el relevo escrito  |
| `$sp-retomar`            | Continuar desde `docs/RELEVO.md`                               |
| `$sp-breve [nivel]`      | Modo cavernícola: `lite`, `normal`, `ultra`, `off`             |

Estas once skills solo se activan cuando las escribes con `$`: no consumen contexto
en el resto de la conversación.

## Subagentes y skills

| Subagente             | Qué hace                                                 |
| --------------------- | -------------------------------------------------------- |
| `spice-explorador`    | Localiza código y documentación (`ruta:línea`)           |
| `spice-implementador` | Implementa una tarea con ciclo prueba → código → prueba  |
| `spice-revisor`       | Revisa con severidades fijas y veredicto                 |
| `spice-git`           | Ramas, commits y PR con informe fijo                     |
| `spice-cronista`      | Registra la sesión con datos verificados                 |

Puedes pedírselos a Codex por su nombre («usa el subagente spice-revisor»). Para
ahorrar, ponles un modelo más ligero añadiendo `model = "…"` en su `.toml`.

**Skills del método** (Codex las usa solo cuando encajan): `cavernicola`,
`contexto-por-capas`, `fragmentacion` y `examen-proyecto`.

## Vigilar el límite del plan

La skill `fragmentacion` funciona mejor si ves lo que te queda. En Codex escribe
`/statusline` y añade a la barra de estado el uso de contexto y los límites del plan:
así sabes cuándo pasar de «construir» a «cerrar» y cuándo hacer `$sp-relevo`.

## Actualizar y desinstalar

**Actualizar**:

```bash
cd agentes-spicenode
sh ./instalar.sh --solo codex --global --actualizar                                    # Linux / macOS
powershell -ExecutionPolicy Bypass -File .\instalar.ps1 -Solo codex -Global -Actualizar   # Windows
```

**Desinstalar**: añade `--desinstalar` / `-Desinstalar`. Quita las skills, los
subagentes y el bloque SPICENODE de `AGENTS.md`.

## Problemas frecuentes

**No aparecen las skills `$sp-…`**: cierra y vuelve a abrir Codex. Comprueba que
existen en `~/.agents/skills/` (o en `.agents/skills/` del proyecto).

**«No se puede ejecutar scripts» (Windows)**: usa el comando completo con
`powershell -ExecutionPolicy Bypass -File …`.

**Ya tenía un `AGENTS.md` global**: no pasa nada, el instalador solo añade el bloque
SPICENODE al final.

## Qué hay en esta carpeta

```
skills/              15 skills: 4 del método + 11 de comando (sp-*)
agents/              5 subagentes spice-*.toml
AGENTS.spicenode.md  bloque con las reglas del método
instalar.ps1 · instalar.sh
```

Hecho por el equipo de **SPICENODE** (Proyecto Intermodular, 2026).
