# agentes-spicenode

**El método de trabajo de SPICENODE para tus asistentes de programación.**

📖 **Documentación completa: https://spicenode.github.io/agentes-spicenode/**

Un examen inicial del proyecto, documentación por capas, subagentes especializados,
ahorro de tokens y relevo entre sesiones para no quedarte nunca a medias. Funciona en
**OpenCode**, **Claude Code** y **Codex**, y un solo instalador lo pone en todos los
que tengas.

```
/sp-inicio  →  examen del proyecto  →  documentación por capas  →  /sp-tarea SP-01  →  …
```

---

## Instalación en un paso

### 1. Descarga el repositorio

```bash
git clone https://github.com/SPICENODE/agentes-spicenode.git
cd agentes-spicenode
```

### 2. Ejecuta el instalador

| Sistema         | Comando                                                                    |
| --------------- | -------------------------------------------------------------------------- |
| Windows         | `powershell -ExecutionPolicy Bypass -File .\instalar.ps1 -Global -Tema -Ajustes` |
| Linux / macOS   | `sh ./instalar.sh --global --tema --ajustes`                               |

El instalador **detecta qué herramientas tienes** y lo instala en todas:

```
  SPICENODE
  [x] OpenCode     detectado
  [x] Claude Code  detectado
  [ ] Codex        no encontrado

---- OpenCode ----
  SPICENODE instalado en ~/.config/opencode
...
---- Resumen ----
  OpenCode     ok
  Claude Code  ok
```

- `-Global` / `--global`: para todos tus proyectos. Sin esta opción se instala solo
  en el proyecto de la carpeta actual (o en la ruta que indiques).
- `-Tema` / `--tema`: activa el tema de colores SPICENODE en OpenCode.
- `-Ajustes` / `--ajustes`: en Claude Code activa la barra de estado, el estilo
  SPICENODE y el bloqueo de comandos Git peligrosos.

### 3. Empieza

Abre tu herramienta en la carpeta de tu proyecto y escribe:

| Herramienta   | Primer comando  |
| ------------- | --------------- |
| OpenCode      | `/sp-inicio`    |
| Claude Code   | `/sp-inicio`    |
| Codex         | `$sp-inicio`    |

El examen genera `AGENTS.md` y la documentación del proyecto. Como todas las
herramientas leen el mismo `AGENTS.md`, cada persona del equipo puede usar la que
prefiera sobre el mismo proyecto.

## Más opciones

| Quiero…                                   | Windows                                   | Linux / macOS                          |
| ----------------------------------------- | ----------------------------------------- | -------------------------------------- |
| Elegir herramientas                       | `.\instalar.ps1 -Global -Solo claude,codex` | `sh ./instalar.sh --global --solo claude,codex` |
| Instalar en todas aunque no se detecten   | `.\instalar.ps1 -Global -Todas`           | `sh ./instalar.sh --global --todas`    |
| Solo en un proyecto                       | `.\instalar.ps1 -Proyecto C:\ruta`        | `sh ./instalar.sh ~/ruta`              |
| **Actualizar** a la última versión        | `.\instalar.ps1 -Global -Actualizar`      | `sh ./instalar.sh --global --actualizar` |
| Desinstalar de todas                      | `.\instalar.ps1 -Global -Desinstalar`     | `sh ./instalar.sh --global --desinstalar` |
| Apagarlo / encenderlo sin perder la configuración | `.\instalar.ps1 -Desactivar` · `-Activar` | `sh ./instalar.sh --desactivar` · `--activar` |

En Windows, antepón `powershell -ExecutionPolicy Bypass -File` si el sistema no deja
ejecutar scripts.

## Activar y desactivar

Para apagar el método un rato (por ejemplo, para trabajar en un proyecto que no lo
usa) sin perder cómo lo tenías configurado:

| Quiero…     | Windows                     | Linux / macOS                 |
| ----------- | --------------------------- | ----------------------------- |
| Apagarlo    | `.\instalar.ps1 -Desactivar` | `sh ./instalar.sh --desactivar` |
| Encenderlo  | `.\instalar.ps1 -Activar`    | `sh ./instalar.sh --activar`    |

- El instalador recuerda las opciones de la última instalación (global o proyecto,
  herramientas, `-Tema`, `-Ajustes`) en `~/.spicenode/instalacion.conf`.
  `-Activar` las reutiliza tal cual.
- Desactivar quita los agentes, comandos, skills, tema, plugin y barra de estado de
  cada herramienta. **No toca la documentación de tus proyectos** (`AGENTS.md`,
  `docs/`, `prompts/`): al reactivar, todo sigue donde estaba.
- En Windows también se quitan de Claude Code la barra de estado y el estilo
  SPICENODE de `settings.json` (los bloqueos de Git se mantienen). En Linux/macOS
  bórralos a mano si los añadiste con `--ajustes`.
- `-Desinstalar` hace lo mismo que desactivar pero además olvida la configuración.

### Desde cada herramienta

Si prefieres no usar el instalador:

| Herramienta  | Cómo desactivarlo                                                                 |
| ------------ | --------------------------------------------------------------------------------- |
| Claude Code (instalado como plugin) | `claude plugin disable spicenode@spicenode` · para volver: `claude plugin enable spicenode@spicenode` |
| Claude Code (instalado con el script) | `/output-style` → **Default** para quitar el estilo; borra `statusLine` de `~/.claude/settings.json` para quitar la barra |
| OpenCode     | Plugin de interfaz: `"plugins": ["*", "-spicenode"]` en `~/.config/opencode/opencode.json` · tema: `/themes` |
| Codex        | Una skill concreta: bloque `[[skills.config]]` con `name = "sp-inicio"` y `enabled = false` en `~/.codex/config.toml` |

Los agentes y comandos de OpenCode, y las reglas que se añaden a `AGENTS.md` en Codex,
no tienen interruptor propio en la herramienta: para ellos usa `-Desactivar`.

## Qué incluye cada versión

|                               | OpenCode                 | Claude Code                    | Codex                          |
| ----------------------------- | ------------------------ | ------------------------------ | ------------------------------ |
| Examen inicial                | `/sp-inicio`             | `/sp-inicio`                   | `$sp-inicio`                   |
| Comandos del día a día        | 9 `/sp-…`                | 9 `/sp-…`                      | 9 skills `$sp-…`               |
| Subagentes                    | 7 agentes                | 5 subagentes + estilo SPICENODE | 5 subagentes + reglas en `AGENTS.md` |
| Skills del método             | 4                        | 4                              | 4                              |
| Ahorro de salida (cavernícola) | `/sp-breve`             | `/sp-breve`                    | `$sp-breve`                    |
| Relevo entre sesiones         | `/sp-relevo` · `/sp-retomar` | `/sp-relevo` · `/sp-retomar` | `$sp-relevo` · `$sp-retomar`   |
| Aspecto                       | Tema + marca en el pie   | Barra de estado con % de contexto | —                           |
| Guía completa                 | [opencode/](opencode/README.md) | [claude/](claude/README.md) | [codex/](codex/README.md)      |

En Claude Code también puedes instalarlo como plugin:
`/plugin marketplace add SPICENODE/agentes-spicenode` y
`/plugin install spicenode@spicenode`.

## Configuración por proyecto y cliente

Consulta la [guía de configuración](config/README.md) para ajustar agentes,
modelos, flujos, idioma y detalle. El resolutor muestra los valores efectivos
y su procedencia y admite restricciones suministradas por el invocador.
El plan de agentes compila perfiles y asignaciones por cliente para su revisión.
También valida modelos y opciones contra el inventario del cliente y muestra
qué selección emite y cuál se ha observado.

## Estructura del repositorio

```
instalar.ps1 · instalar.sh           instalador único
metodo/                              fuente de roles, comandos, skills y plantillas
config/                              esquema, valores base y ejemplos de configuración
scripts/adaptadores/                  perfiles de OpenCode, Claude Code y Codex
scripts/generar-versiones.py          generador de los tres clientes
opencode/ · claude/ · codex/          versiones distribuidas
.claude-plugin/                      marketplace de Claude Code
```

Para contribuir, edita [la fuente del método](metodo/README.md) y ejecuta estos
comandos desde la raíz con Python 3.11 o posterior.

```sh
python scripts/generar-versiones.py
python scripts/generar-versiones.py --check
python -B -m unittest discover -s tests
```

Las salidas generadas están listadas en el
[inventario de artefactos](scripts/artefactos-generados.json). Los instaladores,
manifiestos, README, tema, plugins y barra de estado se editan a mano. Los
[adaptadores](docs/ADR-001-metodo-adaptadores.md) describen las capacidades y
límites de cada cliente.

Hecho por el equipo de **SPICENODE** (Proyecto Intermodular, 2026).
