"""Formatos de salida y capacidades de los clientes del método."""

import json
import re
import tomllib

CLIENTES = {"opencode": "OpenCode", "claude": "Claude Code", "codex": "Codex"}
PERMISOS = {
    "opencode": "configuracion nativa; aplicacion no verificada",
    "claude": "tools y allowed-tools nativos; aplicacion no verificada",
    "codex": "sin configuracion equivalente por rol",
}

CONSULTAS = {
    "estado": "git status --short --branch",
    "diff": "git diff --stat HEAD",
    "ultimos-cinco": "git log --oneline -5",
    "ultimos-tres": "git log --oneline -3",
}
DELEGACION = {
    "spice-explorador": "Delega la búsqueda en el subagente `{agente}` y devuelve su resultado tal cual.",
    "spice-revisor": "Delega la revisión en el subagente `{agente}` y devuelve su informe tal cual.",
    "spice-git": "Delega la operación en el subagente `{agente}`. Antes de cualquier push o PR, pide mi autorización.",
    "spice-cronista": "Delega el registro en el subagente `{agente}`.",
}
CLAUDE_IMPORT = (
    "# Instrucciones del proyecto\n\n@AGENTS.md\n\n"
    "El contexto del proyecto vive en `AGENTS.md` y en `docs/`.\n"
    "Este archivo solo lo importa para que Claude Code lo cargue en cada sesión.\n"
)
INTRO = (
    "Eres **Spice**, el agente principal del método SPICENODE. Tu objetivo es entregar\n"
    "trabajo correcto gastando el mínimo de tokens."
)


def validar_perfil(cliente, perfil, catalogo):
    campos = {"version_probada", "estado_verificacion", "capacidades"}
    if cliente != "codex":
        campos.update({"roles", "comandos"})
    if cliente == "opencode":
        campos.add("nombres_skills")
    if set(perfil) != campos:
        raise ValueError(f"{cliente}: campos del adaptador inválidos")
    version = perfil["version_probada"]
    if version is not None and (not isinstance(version, str) or not version.strip()):
        raise ValueError(f"{cliente}: versión probada inválida")
    estado = "sin prueba en cliente" if version is None else "probado en cliente"
    if perfil["estado_verificacion"] != estado:
        raise ValueError(f"{cliente}: estado de verificación incompatible con la versión")
    capacidades = perfil["capacidades"]
    modos = {
        "invocacion": "nativa",
        "delegacion": "nativa",
        "argumentos": "conversacional" if cliente == "codex" else "nativa",
        "consultas": "instrucciones" if cliente == "codex" else "expansion nativa",
        "permisos": PERMISOS[cliente],
    }
    if cliente == "codex":
        modos["invocacion_explicita"] = "politica nativa"
    if not isinstance(capacidades, dict) or set(capacidades) - (modos.keys() | {"preguntas"}):
        raise ValueError(f"{cliente}: declaración de capacidades inválida")
    for nombre, modo in modos.items():
        declarado = capacidades.get(nombre)
        if declarado is None:
            raise ValueError(f"{cliente}: falta la capacidad requerida {nombre} ({modo})")
        if declarado != modo:
            raise ValueError(f"{cliente}: modo incompatible de {nombre}: {declarado!r}; se espera {modo}")
    preguntas = (None, "conversacional")
    if cliente != "codex":
        preguntas += ("nativa con alternativa conversacional",)
    if capacidades.get("preguntas") not in preguntas:
        raise ValueError(f"{cliente}: modo incompatible de preguntas: {capacidades['preguntas']!r}")
    if cliente == "codex":
        return

    roles = perfil["roles"]
    esperados = {nombre for nombre, rol in catalogo["roles"].items()
                 if cliente == "opencode" or rol["funcion"] == "delegado"}
    if not isinstance(roles, dict) or roles.keys() != esperados:
        raise ValueError(f"{cliente}: los ajustes de roles deben corresponder al catálogo")
    for nombre, ajustes in roles.items():
        validar_rol(cliente, nombre, ajustes, catalogo["roles"][nombre]["funcion"])
    comandos = perfil["comandos"]
    if not isinstance(comandos, dict) or comandos.keys() - catalogo["comandos"].keys():
        raise ValueError(f"{cliente}: referencia de comando desconocida")
    for nombre, ajustes in comandos.items():
        if not isinstance(ajustes, dict):
            raise ValueError(f"{cliente}/{nombre}: ajustes de comando inválidos")
        if cliente == "claude":
            herramientas = ajustes.get("allowed-tools")
            if set(ajustes) != {"allowed-tools"} or not isinstance(herramientas, str) or not re.fullmatch(
                r"Bash\(git (?:diff|status|log):\*\)(?:, Bash\(git (?:diff|status|log):\*\))*",
                herramientas,
            ):
                raise ValueError(f"{cliente}/{nombre}: allowed-tools inválido")
        elif (set(ajustes) - {"subagent", "argumentos"}
              or ("subagent" in ajustes and type(ajustes["subagent"]) is not bool)
              or ("argumentos" in ajustes and ajustes["argumentos"] != "primero")):
            raise ValueError(f"{cliente}/{nombre}: ajustes de comando inválidos")
    if cliente == "opencode":
        skills = perfil["nombres_skills"]
        if not isinstance(skills, dict) or skills.keys() != catalogo["skills"].keys() or any(
            not isinstance(valor, str) or not valor.strip() or "\n" in valor or "\r" in valor
            for valor in skills.values()
        ):
            raise ValueError(f"{cliente}: nombres de skills inválidos")


def validar_rol(cliente, nombre, ajustes, funcion):
    if not isinstance(ajustes, dict) or not isinstance(ajustes.get("color"), str):
        raise ValueError(f"{cliente}/{nombre}: ajustes de rol inválidos")
    color = ajustes["color"]
    if cliente == "claude":
        if set(ajustes) - {"color", "tools"} or color not in {"blue", "green", "yellow", "purple", "cyan"}:
            raise ValueError(f"{cliente}/{nombre}: ajustes de rol inválidos")
        herramientas = ajustes.get("tools", "")
        if "tools" in ajustes and (not isinstance(herramientas, str)
                                  or not re.fullmatch(r"[A-Za-z]+(?:, [A-Za-z]+)*", herramientas)):
            raise ValueError(f"{cliente}/{nombre}: lista tools inválida")
        return
    modos = {"principal": "primary", "entrevista": "all", "delegado": "subagent"}
    if (set(ajustes) - {"mode", "color", "steps", "permissions"}
            or ajustes.get("mode") != modos[funcion] or not re.fullmatch(r"#[a-fA-F0-9]{6}", color)):
        raise ValueError(f"{cliente}/{nombre}: modo, color o campos de rol inválidos")
    if "steps" in ajustes and (type(ajustes["steps"]) is not int or ajustes["steps"] < 1):
        raise ValueError(f"{cliente}/{nombre}: steps debe ser un entero positivo")
    permisos = ajustes.get("permissions", [])
    if not isinstance(permisos, list) or not all(
        isinstance(permiso, list) and len(permiso) == 3
        and permiso[0] in ("shell", "edit")
        and isinstance(permiso[1], str) and permiso[1].strip()
        and "\n" not in permiso[1] and "\r" not in permiso[1]
        and permiso[2] in ("allow", "ask", "deny")
        for permiso in permisos
    ):
        raise ValueError(f"{cliente}/{nombre}: permissions inválido")


def yaml_texto(valor):
    if (re.search(r":(?:\s|$)|(?:^|\s)#", valor) or valor[0] in "-?:,[]{}#&*!|>'\"%@`$"
            or valor.lower() in {"true", "false", "null", "yes", "no", "on", "off", "~"}
            or re.fullmatch(r"[0-9.+-]+", valor)):
        return json.dumps(valor, ensure_ascii=False)
    return valor


def campos_modelo_yaml(modelo):
    return [f"{clave}: {json.dumps(valor, ensure_ascii=False)}" for clave, valor in modelo.items()]


def campos_modelo_toml(modelo):
    return "".join(f"{clave} = {json.dumps(valor)}\n" for clave, valor in modelo.items())


def markdown(campos, cuerpo):
    return "---\n" + "\n".join(campos) + "\n---\n\n" + cuerpo


RESTRICCION_PUBLICACION = (
    "La política obligatoria prohíbe publicar. Detén cualquier push o apertura de PR "
    "aunque el usuario lo autorice, y deja la publicación pendiente."
)
BLOQUE_PUBLICACION = re.compile(
    r"\{\{#publicacion\}\}\n(.*?)(?:\{\{:publicacion\}\}\n(.*?))?\{\{/publicacion\}\}\n", re.S
)
LLAMADAS_ROL = re.compile(r"\{\{rol:([a-z0-9-]+)\}\}")


def segun_publicacion(texto, publicar):
    return BLOQUE_PUBLICACION.sub(lambda bloque: bloque[1] if publicar else (bloque[2] or ""), texto)


def modo_flujo(cliente, catalogo, perfil, comando, agente):
    rol = catalogo["comandos"][comando]["rol"]
    requiere_subagente = catalogo["roles"][rol]["funcion"] == "delegado"
    if cliente == "opencode":
        subagente = perfil["comandos"].get(comando, {}).get("subagent", requiere_subagente)
        return "delegado" if subagente else "directo"
    return "delegado" if requiere_subagente or agente != rol else "en_linea"


def renderizar(catalogo, textos, cliente, perfil, *, asignaciones=None, flujos=None,
               agentes_paquete=None, terminal=True, delegacion=True, publicacion=True,
               roles_pendientes=None, modelos=None):
    validar_perfil(cliente, perfil, catalogo)
    modelos = modelos or {}
    salida = {}
    rutas_ocupadas = set()

    def agregar(ruta, contenido):
        clave = ruta.casefold()
        if clave in rutas_ocupadas:
            raise ValueError(f"{cliente}: colisión entre rutas de salida: {ruta}")
        rutas_ocupadas.add(clave)
        salida[ruta] = contenido

    comandos = catalogo["comandos"]
    roles = catalogo["roles"]
    skills = catalogo["skills"]
    principal = next(nombre for nombre, rol in roles.items() if rol["funcion"] == "principal")
    entrevista = next(nombre for nombre, rol in roles.items() if rol["funcion"] == "entrevista")
    prefijo = "$" if cliente == "codex" else "/"
    preguntas = "un único mensaje con las preguntas numeradas"
    alternativa_preguntas = ""
    if perfil["capacidades"].get("preguntas") == "nativa con alternativa conversacional":
        herramienta = ("la herramienta AskUserQuestion (hasta 4 preguntas por llamada)" if cliente == "claude"
                       else "la herramienta de preguntas")
        preguntas = herramienta
        alternativa_preguntas = (" Si no está disponible, envía un único mensaje con las preguntas numeradas "
                                 "por ronda.")
    tabla_instrucciones = "| `AGENTS.md`          | `AGENTS.md`                      |"
    if cliente != "opencode":
        tabla_instrucciones = "| `AGENTS.plantilla.md` | `AGENTS.md`                     |"
    if cliente == "claude":
        tabla_instrucciones += "\n| `CLAUDE.plantilla.md` | `CLAUDE.md` (importa `AGENTS.md`) |"

    def destino_rol(rol):
        return rol if asignaciones is None else asignaciones[rol]

    def consulta(clave):
        if not terminal:
            return "Consulta omitida en el plan. El terminal está desactivado."
        if clave == "inicio":
            if cliente == "opencode":
                return "Estado actual del directorio:\n!`git status --short --branch`\n\nArchivos de primer nivel:\n!`git ls-files`"
            return ("Empieza ejecutando `git status --short --branch` y `git ls-files` "
                    "(si no es un repositorio Git, lista la carpeta). "
                    "Si falta el terminal, indica qué consulta queda pendiente.")
        operacion = CONSULTAS[clave]
        if cliente == "codex":
            return (f"Ejecuta `{operacion}` y usa su salida. "
                    "Si falta el terminal, indica qué consulta queda pendiente.")
        return f"!`{operacion}`"

    def render(texto, origen, comando=None, *, escalar=False):
        texto = segun_publicacion(texto, publicacion)

        def resolver(coincidencia):
            token = coincidencia[1]
            tipo, _, clave = token.partition(":")
            if escalar and tipo not in ("comando", "cliente"):
                raise ValueError(f"{origen}: marcador no permitido en un escalar: {token}")
            if tipo == "comando" and clave in comandos:
                if flujos is not None and clave not in flujos:
                    return f"el flujo {clave} está desactivado (deja ese paso pendiente)"
                return prefijo + clave
            if tipo in ("rol", "nombre-rol") and clave in roles and roles[clave]["funcion"] == "delegado":
                destino = destino_rol(clave)
                if destino is None:
                    return "el rol sin agente activo (deja este paso pendiente)"
                if tipo == "nombre-rol":
                    return f"`{destino}`"
                if not delegacion:
                    return "el rol sin delegación disponible (deja este paso pendiente)"
                if roles_pendientes and clave in roles_pendientes.get(comando, ()):
                    return "el rol sin autorización de delegación en este flujo (deja el paso pendiente)"
                return f"`@{destino}`" if cliente == "opencode" else f"el subagente `{destino}`"
            if tipo == "consulta" and comando and clave in CONSULTAS.keys() | {"inicio"}:
                return consulta(clave)
            if token == "argumentos" and comando:
                if cliente == "codex":
                    return f"lo que el usuario escriba después de `${comando}`"
                if cliente == "opencode" and perfil["comandos"].get(comando, {}).get("argumentos") == "primero":
                    return "$1"
                return "$ARGUMENTS"
            valores = {
                "cliente": CLIENTES[cliente],
                "preguntas": preguntas,
                "alternativa-preguntas": alternativa_preguntas,
                "plantillas-instrucciones": tabla_instrucciones,
                "introduccion": "" if cliente == "codex" else INTRO,
            }
            if token in valores:
                return valores[token]
            raise ValueError(f"{origen}: marcador o referencia inválida {{{{{token}}}}}")
        resultado = re.sub(r"\{\{([\w:-]+)\}\}", resolver, texto)
        if "{{" in resultado or "}}" in resultado:
            raise ValueError(f"{origen}: marcador sin cerrar o con formato inválido")
        if escalar and (not resultado.strip() or any(ord(letra) < 32 for letra in resultado)):
            raise ValueError(f"{origen}: se esperaba un escalar de una línea")
        return resultado

    def cuerpo(origen, comando=None):
        return render(textos[origen], origen, comando)

    def instrucciones(contenido):
        if publicacion:
            return contenido
        return RESTRICCION_PUBLICACION + "\n\n" + contenido

    def metadato(familia, nombre, definicion, campo):
        return render(definicion[campo], f"catalogo.json:{familia}/{nombre}/{campo}", escalar=True)

    for nombre, skill in skills.items():
        for referencia in skill["referencias"]:
            ruta = f"skills/{nombre}/{referencia}"
            destino = ruta
            if referencia == "references/plantillas/instrucciones.md":
                plantilla = "AGENTS.md" if cliente == "opencode" else "AGENTS.plantilla.md"
                destino = ruta.removesuffix("instrucciones.md") + plantilla
                if cliente == "claude":
                    agregar(ruta.removesuffix("instrucciones.md") + "CLAUDE.plantilla.md", CLAUDE_IMPORT)
            agregar(destino, cuerpo(ruta))
        ruta = f"skills/{nombre}/SKILL.md"
        titulo = perfil["nombres_skills"][nombre] if cliente == "opencode" else nombre
        campos = [f"name: {yaml_texto(titulo)}", f"description: {yaml_texto(metadato('skills', nombre, skill, 'descripcion'))}"]
        agregar(ruta, markdown(campos, instrucciones(cuerpo(ruta))))

    for nombre, rol in roles.items():
        if agentes_paquete is not None and nombre not in agentes_paquete:
            continue
        cuerpo_rol = instrucciones(cuerpo(f"roles/{nombre}.md"))
        descripcion = metadato("roles", nombre, rol, "descripcion")
        modelo = modelos.get(nombre, {})
        if cliente == "opencode":
            ajustes = perfil["roles"][nombre]
            campos = [f"description: {yaml_texto(descripcion)}", f"mode: {ajustes['mode']}",
                      f"color: {json.dumps(ajustes['color'])}"]
            campos.extend(campos_modelo_yaml(modelo))
            if "steps" in ajustes:
                campos.append(f"steps: {ajustes['steps']}")
            excluidas = {accion for accion, disponible in (("shell", terminal), ("subagent", delegacion))
                         if not disponible}
            permisos = [regla for regla in ajustes.get("permissions", ()) if regla[0] not in excluidas]
            permisos.extend((accion, "*", "deny") for accion in sorted(excluidas))
            if permisos:
                campos.append("permissions:")
                for accion, recurso, efecto in permisos:
                    campos.extend((f"  - action: {accion}",
                                   f"    resource: {json.dumps(recurso, ensure_ascii=False)}",
                                   f"    effect: {efecto}"))
            agregar(f"agents/{nombre}.md", markdown(campos, cuerpo_rol))
        elif rol["funcion"] == "delegado" and cliente == "claude":
            ajustes = perfil["roles"][nombre]
            campos = [f"name: {nombre}", f"description: {yaml_texto(descripcion)}"]
            if "tools" in ajustes:
                campos.append(f"tools: {ajustes['tools']}")
            excluidas = [herramienta for herramienta, disponible in (("Bash", terminal), ("Agent", delegacion))
                         if not disponible]
            if excluidas:
                campos.append(f"disallowedTools: {', '.join(excluidas)}")
            if "model" not in modelo:
                campos.append("model: inherit")
            campos.extend(campos_modelo_yaml(modelo))
            campos.append(f"color: {ajustes['color']}")
            agregar(f"agents/{nombre}.md", markdown(campos, cuerpo_rol))
        elif rol["funcion"] == "delegado":
            instrucciones_agente = cuerpo_rol.rstrip()
            contenido = (f"name = {json.dumps(nombre)}\n"
                         f"description = {json.dumps(descripcion, ensure_ascii=False)}\n"
                         f"developer_instructions = '''\n{instrucciones_agente}\n'''\n")
            datos = tomllib.loads(contenido)
            if datos != {"name": nombre, "description": descripcion,
                         "developer_instructions": instrucciones_agente + "\n"}:
                raise ValueError(f"{cliente}/{nombre}: instrucciones TOML inválidas")
            contenido += campos_modelo_toml(modelo)
            if not terminal:
                contenido += "\n[features]\nshell_tool = false\n"
            agregar(f"agents/{nombre}.toml", contenido)

    for nombre, comando in comandos.items():
        if flujos is not None and nombre not in flujos:
            continue
        rol = comando["rol"]
        agente = destino_rol(rol)
        delegado = modo_flujo(cliente, catalogo, perfil, nombre, agente) == "delegado"
        contenido = cuerpo(f"comandos/{nombre}.md", nombre)
        if roles_pendientes and roles_pendientes.get(nombre):
            contenido = ("Las delegaciones quedan pendientes donde el flujo indica que el agente "
                         "ejecutor carece de autorización. Omite esos pasos.\n\n" + contenido)
        descripcion = metadato("comandos", nombre, comando, "descripcion")
        uso = metadato("comandos", nombre, comando, "uso")
        if cliente == "opencode":
            campos = [f"description: {yaml_texto(descripcion)}", f"agent: {yaml_texto(agente)}"]
            if agente != rol:
                campos.append(f"subagent: {str(delegado).lower()}")
            elif "subagent" in perfil["comandos"].get(nombre, {}):
                campos.append(f"subagent: {str(perfil['comandos'][nombre]['subagent']).lower()}")
        else:
            if rol == entrevista and not delegado:
                contenido = cuerpo(f"roles/{entrevista}.md") + "\n---\n\n" + contenido
            elif rol in DELEGACION:
                contenido = contenido.rstrip() + "\n\n" + DELEGACION[rol].format(agente=agente) + "\n"
            elif delegado:
                contenido = contenido.rstrip() + f"\n\nDelega la tarea en el subagente `{agente}`.\n"
            if delegado:
                if agente != rol:
                    contenido = (f"Entrega este procedimiento al subagente `{agente}` para que "
                                 "lo ejecute y comunica su resultado.\n\n" + contenido)
                contenido += ("\nSi el subagente no está disponible, informa de la limitación "
                              "y deja la comprobación delegada pendiente.\n")
            if cliente == "claude":
                campos = [f"description: {yaml_texto(descripcion)}",
                          f"argument-hint: {json.dumps(uso, ensure_ascii=False)}"]
                herramientas = perfil["comandos"].get(nombre, {}).get("allowed-tools")
                if herramientas and terminal:
                    campos.append(f"allowed-tools: {herramientas}")
            else:
                descripcion += f" Solo cuando el usuario escriba ${nombre}. Uso: ${nombre} {uso}"
                campos = [f"name: {nombre}", f"description: {yaml_texto(descripcion)}"]
                agregar(f"skills/{nombre}/agents/openai.yaml", "policy:\n  allow_implicit_invocation: false\n")
        ruta = f"skills/{nombre}/SKILL.md" if cliente == "codex" else f"commands/{nombre}.md"
        agregar(ruta, markdown(campos, instrucciones(contenido)))

    if destino_rol(principal) != principal or (agentes_paquete is not None and principal not in agentes_paquete):
        return salida

    contenido = instrucciones(cuerpo(f"roles/{principal}.md"))
    if cliente == "claude":
        descripcion = "Método SPICENODE: contexto por capas, subagentes, presupuesto vigilado y respuestas breves."
        agregar("output-styles/spicenode.md", markdown(
            ["name: SPICENODE", f"description: {yaml_texto(descripcion)}", "keep-coding-instructions: true"],
            contenido,
        ))
    elif cliente == "codex":
        secciones = re.sub(r"^## ", "### ", contenido.strip(), flags=re.M)
        agregar("AGENTS.spicenode.md",
            f"<!-- spicenode:inicio -->\n## Método SPICENODE\n\n{secciones}\n<!-- spicenode:fin -->\n"
        )
    return salida
