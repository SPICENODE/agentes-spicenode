"""Regenera las versiones Claude Code y Codex del mod a partir de opencode/.

La fuente única del método es opencode/ (agentes, comandos y skills). Este script
reescribe solo las partes derivadas de claude/ y codex/; los instaladores, la barra
de estado, los README y los manifiestos se mantienen a mano.

Uso (desde la raíz del repositorio):  python scripts/generar-versiones.py
"""
import re, shutil, sys
from pathlib import Path

repo = Path(__file__).resolve().parent.parent
src = repo / 'opencode'
GENERADOS = {
    'claude': ['agents', 'commands', 'skills', 'output-styles'],
    'codex': ['agents', 'skills', 'AGENTS.spicenode.md'],
}
target = out = TOOL = None
SUBAGENTS = ['spice-explorador', 'spice-implementador', 'spice-revisor', 'spice-git', 'spice-cronista']
METHOD_SKILLS = ['cavernicola', 'contexto-por-capas', 'fragmentacion', 'examen-proyecto']


def split(md: str):
    m = re.match(r'^---\n(.*?)\n---\n?(.*)$', md, re.S)
    return (m.group(1), m.group(2).lstrip('\n')) if m else ('', md)


def field(front: str, key: str) -> str:
    m = re.search(rf'^{key}:\s*(.*)$', front, re.M)
    return m.group(1).strip().strip('"') if m else ''


def adapt(text: str) -> str:
    text = re.sub(r'`?@(spice-[a-z]+)`?', r'el subagente `\1`', text)
    text = text.replace('OpenCode (método SPICENODE)', f'{TOOL} (método SPICENODE)')
    if target == 'claude':
        text = text.replace('la herramienta de preguntas', 'la herramienta AskUserQuestion (hasta 4 preguntas por llamada)')
        text = text.replace('Usa la herramienta de preguntas', 'Usa la herramienta AskUserQuestion (hasta 4 preguntas por llamada)')
    else:
        text = text.replace('la herramienta de preguntas', 'un único mensaje con las preguntas numeradas')
        text = text.replace('Usa la herramienta de preguntas', 'Pregunta en un único mensaje numerado')
        text = re.sub(r'(?<![\w/.])/sp-([a-z]+)', r'$sp-\1', text)
    text = text.replace('(skill `cavernicola`', '(skill `cavernicola`')
    return text


def write(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8', newline='\n')


# ---------------------------------------------------------------- skills
def copy_method_skills(dest_root: Path):
    for s in METHOD_SKILLS:
        shutil.copytree(src / 'skills' / s, dest_root / s)
        p = dest_root / s / 'SKILL.md'
        front, body = split(p.read_text(encoding='utf-8'))
        desc = field(front, 'description')
        write(p, f'---\nname: {s}\ndescription: {desc}\n---\n\n{adapt(body)}')
    plant = dest_root / 'examen-proyecto' / 'references' / 'plantillas'
    (plant / 'AGENTS.md').rename(plant / 'AGENTS.plantilla.md')
    sk = dest_root / 'examen-proyecto' / 'SKILL.md'
    t = sk.read_text(encoding='utf-8')
    t = t.replace('| `AGENTS.md`          | `AGENTS.md`                      |',
                  '| `AGENTS.plantilla.md` | `AGENTS.md`                     |')
    if target == 'claude':
        write(plant / 'CLAUDE.plantilla.md',
              '# Instrucciones del proyecto\n\n@AGENTS.md\n\nEl contexto del proyecto vive en `AGENTS.md` y en `docs/`.\n'
              'Este archivo solo lo importa para que Claude Code lo cargue en cada sesión.\n')
        t = t.replace('| `AGENTS.plantilla.md` | `AGENTS.md`                     |',
                      '| `AGENTS.plantilla.md` | `AGENTS.md`                     |\n| `CLAUDE.plantilla.md` | `CLAUDE.md` (importa `AGENTS.md`) |')
    write(sk, t)


# ---------------------------------------------------------------- comandos
COMMANDS = {
    'sp-inicio': ('[idea del proyecto]', None),
    'sp-spec': ('SP-xx', None),
    'sp-rapida': ('SP-xx o tarea corta', None),
    'sp-tarea': ('SP-xx', None),
    'sp-buscar': ('<qué buscar>', None),
    'sp-revisar': ('[contexto]', 'Bash(git diff:*)'),
    'sp-pr': ('[#issue o descripción]', 'Bash(git status:*)'),
    'sp-registro': ('[notas]', 'Bash(git log:*), Bash(git status:*)'),
    'sp-relevo': ('[motivo]', None),
    'sp-retomar': ('[notas]', 'Bash(git log:*)'),
    'sp-breve': ('[lite|normal|ultra|off]', None),
}

DELEGATE = {
    'spice-explorador': 'Delega la búsqueda en el subagente `spice-explorador` y devuelve su resultado tal cual.',
    'spice-revisor': 'Delega la revisión en el subagente `spice-revisor` y devuelve su informe tal cual.',
    'spice-git': 'Delega la operación en el subagente `spice-git`. Antes de cualquier push o PR, pide mi autorización.',
    'spice-cronista': 'Delega el registro en el subagente `spice-cronista`.',
}

ENTREVISTADOR = src / 'agents' / 'spice-entrevistador.md'


def command_body(name: str, body: str, agent: str) -> str:
    body = body.replace('$1', '$ARGUMENTS')
    if name == 'sp-inicio':
        _, ent = split(ENTREVISTADOR.read_text(encoding='utf-8'))
        body = re.sub(r'Estado actual del directorio:\n!`[^`]*`\n\nArchivos de primer nivel:\n!`[^`]*`\n\n',
                      'Empieza ejecutando `git status --short --branch` y `git ls-files` (si no es un repositorio Git, lista la carpeta).\n\n', body)
        body = adapt(ent) + '\n---\n\n' + body
    if target == 'codex':
        body = re.sub(r'!`([^`]*)`', r'Ejecuta `\1` y usa su salida.', body)
    if agent in DELEGATE:
        body = body.rstrip() + '\n\n' + DELEGATE[agent] + '\n'
    return adapt(body)


# ---------------------------------------------------------------- Claude Code
def build_claude():
    copy_method_skills(out / 'skills')
    colors = {'spice-explorador': 'blue', 'spice-implementador': 'green', 'spice-revisor': 'yellow',
              'spice-git': 'purple', 'spice-cronista': 'cyan'}
    tools = {'spice-explorador': 'Read, Grep, Glob, Bash', 'spice-revisor': 'Read, Grep, Glob, Bash',
             'spice-git': 'Read, Grep, Glob, Bash', 'spice-cronista': 'Read, Grep, Glob, Edit, Write, Bash',
             'spice-implementador': None}
    for a in SUBAGENTS:
        front, body = split((src / 'agents' / f'{a}.md').read_text(encoding='utf-8'))
        fm = [f'name: {a}', f'description: {field(front, "description")}']
        if tools[a]:
            fm.append(f'tools: {tools[a]}')
        fm += ['model: inherit', f'color: {colors[a]}']
        write(out / 'agents' / f'{a}.md', '---\n' + '\n'.join(fm) + '\n---\n\n' + adapt(body))
    for c, (hint, allowed) in COMMANDS.items():
        front, body = split((src / 'commands' / f'{c}.md').read_text(encoding='utf-8'))
        agent = field(front, 'agent')
        fm = [f'description: {field(front, "description")}', f'argument-hint: "{hint}"']
        if allowed:
            fm.append(f'allowed-tools: {allowed}')
        write(out / 'commands' / f'{c}.md', '---\n' + '\n'.join(fm) + '\n---\n\n' + command_body(c, body, agent))
    front, body = split((src / 'agents' / 'spice.md').read_text(encoding='utf-8'))
    write(out / 'output-styles' / 'spicenode.md',
          '---\nname: SPICENODE\ndescription: Método SPICENODE: contexto por capas, subagentes, presupuesto vigilado y respuestas breves.\n'
          'keep-coding-instructions: true\n---\n\n' + adapt(body))


# ---------------------------------------------------------------- Codex
def toml_ml(text: str) -> str:
    assert "'''" not in text
    return "'''\n" + text.rstrip() + "\n'''"


def build_codex():
    copy_method_skills(out / 'skills')
    for c, (hint, _) in COMMANDS.items():
        front, body = split((src / 'commands' / f'{c}.md').read_text(encoding='utf-8'))
        agent = field(front, 'agent')
        desc = field(front, 'description').replace('/sp-', '$sp-')
        body = command_body(c, body, agent).replace('$ARGUMENTS', 'lo que el usuario escriba después de `$' + c + '`')
        d = out / 'skills' / c
        write(d / 'SKILL.md', f'---\nname: {c}\ndescription: {desc} Solo cuando el usuario escriba ${c}. Uso: ${c} {hint}\n---\n\n{body}')
        write(d / 'agents' / 'openai.yaml', 'policy:\n  allow_implicit_invocation: false\n')
    for a in SUBAGENTS:
        front, body = split((src / 'agents' / f'{a}.md').read_text(encoding='utf-8'))
        desc = field(front, 'description').replace('"', "'")
        write(out / 'agents' / f'{a}.toml',
              f'name = "{a}"\ndescription = "{desc}"\ndeveloper_instructions = {toml_ml(adapt(body))}\n')
    _, body = split((src / 'agents' / 'spice.md').read_text(encoding='utf-8'))
    body = adapt(body).replace('Eres **Spice**, el agente principal del método SPICENODE.',
                               'Trabajas con el **método SPICENODE**.')
    body = re.sub(r'^## ', '### ', body.split('\n', 2)[2].strip(), flags=re.M)
    write(out / 'AGENTS.spicenode.md', '<!-- spicenode:inicio -->\n## Método SPICENODE\n\n' + body + '\n<!-- spicenode:fin -->\n')


for target in ('claude', 'codex'):
    out = repo / target
    TOOL = {'claude': 'Claude Code', 'codex': 'Codex'}[target]
    for parte in GENERADOS[target]:
        ruta = out / parte
        if ruta.is_dir():
            shutil.rmtree(ruta)
        elif ruta.exists():
            ruta.unlink()
    build_claude() if target == 'claude' else build_codex()
    print(f'{target}/ regenerado')
