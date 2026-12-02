"""Compila perfiles de cliente y flujos sin instalarlos ni ejecutar el host."""

from graphlib import CycleError, TopologicalSorter
import hashlib
import json

if __package__:
    from .adaptadores import (LLAMADAS_ROL, RESTRICCION_PUBLICACION, campos_modelo_toml, campos_modelo_yaml,
                                markdown, modo_flujo, renderizar, segun_publicacion, yaml_texto)
    from .modelos import resolver_modelos
    from .configuracion import nombre_nativo, objeto, validar_nombre_nativo
    from .fuente_metodo import leer_json, leer_metodo, ruta_segura
else:
    from adaptadores import (LLAMADAS_ROL, RESTRICCION_PUBLICACION, campos_modelo_toml, campos_modelo_yaml,
                                markdown, modo_flujo, renderizar, segun_publicacion, yaml_texto)
    from modelos import resolver_modelos
    from configuracion import nombre_nativo, objeto, validar_nombre_nativo
    from fuente_metodo import leer_json, leer_metodo, ruta_segura

RESERVADOS_HOST = {
    "opencode": {"build", "plan", "general", "explore", "compaction", "title", "summary"},
    "claude": {"general-purpose", "explore", "plan", "statusline-setup", "claude-code-guide", "web-fetch"},
    "codex": {"default", "worker", "explorer"},
}
ACCIONES_OPENCODE = {
    "lectura": ("read", "grep", "glob"),
    "edicion": ("edit",),
    "terminal": ("shell",),
    "delegacion": ("subagent",),
    "web": ("webfetch", "websearch"),
}
HERRAMIENTAS_CLAUDE = {
    "lectura": ("Read", "Grep", "Glob"),
    "edicion": ("Edit", "Write"),
    "terminal": ("Bash",),
    "delegacion": ("Agent",),
}
CAPACIDADES_CLIENTE = {
    "opencode": set(ACCIONES_OPENCODE),
    "claude": set(HERRAMIENTAS_CLAUDE),
    "codex": {"lectura", "edicion", "terminal", "delegacion"},
}


def error(ruta, mensaje):
    raise ValueError(f"{ruta}: {mensaje}")


def nombres_inventario(documento, cliente):
    objeto(documento, "inventario-host:$", permitidas=("version", "cliente", "agentes"),
           requeridas=("version", "cliente", "agentes"))
    if type(documento["version"]) is not int or documento["version"] != 1:
        error("inventario-host:$.version", "versión incompatible")
    if documento["cliente"] != cliente:
        error("inventario-host:$.cliente", "el inventario corresponde a otro cliente")
    if not isinstance(documento["agentes"], list):
        error("inventario-host:$.agentes", "se esperaba una lista de nombres")
    nombres = {}
    for indice, nombre in enumerate(documento["agentes"]):
        campo = f"inventario-host:$.agentes[{indice}]"
        validar_nombre_nativo(nombre, campo)
        clave = nombre.casefold()
        if clave in nombres:
            error(campo, "nombre duplicado sin distinguir mayúsculas")
        nombres[clave] = nombre
    return nombres


def comprobar_nombres(agentes, roles, cliente, inventario):
    vistos = {nombre.casefold() for nombre in roles}
    for clave, agente in agentes.items():
        perfil = agente.get("perfil")
        if perfil is None:
            continue
        ruta = f"configuracion:$.agentes.{clave}.perfil"
        nombre = nombre_nativo(clave, agente)
        normalizado = nombre.casefold()
        if normalizado in vistos:
            error(ruta, "nombre nativo en conflicto con otro agente o con el paquete")
        vistos.add(normalizado)
        if "referencia" in perfil:
            if agente["activo"] and inventario.get(normalizado) != nombre:
                error(f"{ruta}.referencia", "el nombre exacto no figura en el inventario del cliente")
        elif normalizado in inventario or normalizado in RESERVADOS_HOST[cliente]:
            error(ruta, "nombre nativo en conflicto con un agente del cliente")


def delegaciones(efectiva, catalogo, textos, cliente, seleccionables, destinos_herramienta,
                 flujos, principal, publicar):
    agentes = efectiva["agentes"]
    asignados = efectiva["roles"]
    acciones = efectiva["politicas"]
    grafo = {nombre: [] for nombre in agentes}
    roles_pendientes = {}

    def comprobar_destino(destino, ruta):
        if destino not in agentes:
            error(ruta, "agente de destino inexistente")
        if not agentes[destino]["activo"]:
            error(ruta, "agente de destino desactivado o restringido")
        if destino not in destinos_herramienta:
            error(ruta, "agente de destino sin perfil invocable por la herramienta de delegación")

    def llamadas(actor, cuerpo, ruta, *, flujo=None):
        if not acciones["delegacion"]:
            return
        perfil = agentes.get(actor, {}).get("perfil")
        for rol in LLAMADAS_ROL.findall(segun_publicacion(cuerpo, publicar)):
            destino = asignados.get(rol)
            if destino is None or not agentes[destino]["activo"]:
                continue  # El adaptador deja pendiente la referencia de un rol opcional.
            if flujo is not None and perfil is not None and destino not in perfil.get("delega", ()):
                roles_pendientes.setdefault(flujo, set()).add(rol)
                continue
            comprobar_destino(destino, ruta)
            grafo.setdefault(actor, []).append(destino)

    principal_en_linea = (asignados[principal] == principal and agentes[principal]["activo"])
    for nombre, agente in agentes.items():
        perfil = agente.get("perfil")
        if perfil is None:
            if agente["activo"] and (nombre in seleccionables or nombre == principal and principal_en_linea):
                ruta = f"configuracion:$.agentes.{nombre}"
                llamadas(nombre, textos[f"roles/{nombre}.md"], ruta)
            continue
        ruta = f"configuracion:$.agentes.{nombre}.perfil"
        destinos = perfil.get("delega", [])
        for indice, destino in enumerate(destinos):
            campo = f"{ruta}.delega[{indice}]"
            if destino not in agentes:
                error(campo, "agente de destino inexistente")
            if agente["activo"]:
                comprobar_destino(destino, campo)
            grafo[nombre].append(destino)
        if "referencia" in perfil or not agente["activo"]:
            continue
        capacidades = set(perfil.get("capacidades", ["lectura"]))
        if capacidades - CAPACIDADES_CLIENTE[cliente]:
            error(f"{ruta}.capacidades", f"capacidad no admitida por {cliente}")
        if ("delegacion" in capacidades) != bool(destinos):
            error(f"{ruta}.delega", "la delegación requiere la capacidad y al menos un destino explícito")
        if ("terminal" in capacidades and not acciones["terminal"]
                or "delegacion" in capacidades and not acciones["delegacion"]):
            error(f"{ruta}.capacidades", "capacidad excluida por la configuración efectiva")

    sesion = principal if principal_en_linea else "$sesion"
    for nombre, flujo in flujos.items():
        rol = flujo["rol"]
        agente = asignados[rol]
        actor = sesion if flujo["modo"] == "en_linea" else agente
        ruta = f"configuracion:$.flujos.{nombre}"
        if cliente != "opencode" and flujo["modo"] == "delegado":
            grafo.setdefault(sesion, []).append(agente)
        llamadas(actor, textos[f"comandos/{nombre}.md"], ruta, flujo=nombre)
        if flujo["modo"] == "en_linea" and catalogo["roles"][rol]["funcion"] == "entrevista":
            llamadas(actor, textos[f"roles/{rol}.md"], ruta, flujo=nombre)

    for ruta, cuerpo in textos.items():
        if ruta.startswith("skills/"):
            llamadas("$skills", cuerpo, ruta)
    try:
        TopologicalSorter(grafo).prepare()
    except CycleError as fallo:
        error("configuracion:$.agentes", "ciclo de delegación: " + " → ".join(fallo.args[1]))
    return grafo, roles_pendientes


def componer_flujos(efectiva, activos, seleccionables, cliente, catalogo, adaptador):
    flujos = {}
    for nombre, activo in efectiva["flujos"].items():
        if not activo:
            continue
        ruta = f"configuracion:$.flujos.{nombre}"
        rol = catalogo["comandos"][nombre]["rol"]
        identidad = efectiva["roles"][rol]
        agente = activos.get(identidad)
        if agente is None:
            error(ruta, f"el rol requerido {rol} no tiene un agente activo")
        modo = modo_flujo(cliente, catalogo, adaptador, nombre, agente)
        if modo != "en_linea" and identidad not in seleccionables:
            error(ruta, "el rol requiere un agente con perfil invocable en este cliente")
        if modo == "delegado" and not efectiva["politicas"]["delegacion"]:
            error(ruta, "el flujo requiere delegación, desactivada en la configuración")
        flujos[nombre] = {"rol": rol, "agente": agente, "modo": modo}
    return flujos


def instrucciones(perfil, destinos, acciones, publicar):
    secciones = [perfil["instrucciones"].strip()]
    if perfil.get("alcance"):
        rutas = ", ".join(f"`{ruta}`" for ruta in perfil["alcance"])
        secciones.append(f"Limita el alcance de trabajo solicitado a {rutas}. Deja pendientes las tareas fuera del alcance.")
    if destinos:
        nombres = ", ".join(f"`{nombre}`" for nombre in destinos)
        secciones.append(f"Delega solo en estos agentes del plan: {nombres}.")
    else:
        secciones.append("Realiza el trabajo sin delegar.")
    if not publicar:
        secciones.insert(0, RESTRICCION_PUBLICACION)
    elif not acciones["publicacion"]:
        secciones.append("La publicación queda pendiente de una configuración efectiva que la habilite y de autorización.")
    return "\n\n".join(secciones) + "\n"


def perfil_nativo(cliente, nombre, perfil, destinos, acciones, publicar, modelo):
    descripcion = perfil["descripcion"]
    capacidades = set(perfil.get("capacidades", ["lectura"]))
    cuerpo = instrucciones(perfil, destinos, acciones, publicar)
    if cliente == "codex":
        tope = " Las capacidades declaradas orientan el trabajo; el cliente aplica sus controles."
        cuerpo += "\nCapacidades solicitadas: " + ", ".join(sorted(capacidades)) + "." + tope + "\n"
        contenido = (f"name = {json.dumps(nombre)}\n"
                     f"description = {json.dumps(descripcion, ensure_ascii=False)}\n"
                     f"developer_instructions = {json.dumps(cuerpo, ensure_ascii=False)}\n")
        contenido += campos_modelo_toml(modelo)
        if "terminal" not in capacidades:
            contenido += "\n[features]\nshell_tool = false\n"
        return f"agents/{nombre}.toml", contenido

    campos = [f"description: {json.dumps(descripcion, ensure_ascii=False)}"]
    if cliente == "claude":
        herramientas = [herramienta for capacidad, conjunto in HERRAMIENTAS_CLAUDE.items()
                        if capacidad in capacidades for herramienta in conjunto]
        campos.append(f"name: {yaml_texto(nombre)}")
        if "model" not in modelo:
            campos.append("model: inherit")
        campos.extend(campos_modelo_yaml(modelo))
        campos.append(f"tools: {', '.join(herramientas)}")
    else:
        campos.extend(campos_modelo_yaml(modelo))
        campos.extend(("mode: all", "permissions:"))
        campos.extend(f'  - action: {accion}\n    resource: "*"\n    effect: deny'
                      for capacidad, conjunto in ACCIONES_OPENCODE.items() if capacidad not in capacidades
                      for accion in conjunto)
        if capacidades == CAPACIDADES_CLIENTE[cliente]:
            campos.pop()
    return f"agents/{nombre}.md", markdown(campos, cuerpo)


def planificar(raiz, configuracion, inventario=None, entradas_modelos=None, autorizaciones=()):
    cliente = configuracion["cliente"]
    efectiva = configuracion["configuracion"]
    agentes = efectiva["agentes"]
    acciones = efectiva["politicas"]
    catalogo, textos = leer_metodo(raiz)
    adaptador = leer_json(ruta_segura(raiz, f"scripts/adaptadores/{cliente}.json"))
    declarados = nombres_inventario(inventario, cliente) if inventario is not None else {}
    comprobar_nombres(agentes, catalogo["roles"], cliente, declarados)
    publicar = configuracion["restricciones"]["acciones"]["publicacion"]
    procedencia = configuracion["procedencia"]
    if not publicar:
        efectiva = {**efectiva, "flujos": {**efectiva["flujos"], "sp-pr": False}}
        flujo_pr = procedencia["flujos.sp-pr"]
        procedencia = {**procedencia, "flujos.sp-pr": {
            **flujo_pr, "restricciones": [
                *flujo_pr["restricciones"], *procedencia["politicas.publicacion"]["restricciones"],
            ],
        }}
    activos = {clave: nombre_nativo(clave, agente) for clave, agente in agentes.items() if agente["activo"]}
    base_nativa = {clave for clave in activos if clave in catalogo["roles"]
                   and (cliente == "opencode" or catalogo["roles"][clave]["funcion"] == "delegado")}
    if any(nombre.casefold() in declarados for nombre in base_nativa):
        error("inventario-host:$.agentes", "un agente del paquete ya existe en el cliente y el plan lo sobrescribiría")
    propios = {clave for clave in activos if "perfil" in agentes[clave]}
    seleccionables = base_nativa | propios
    destinos_herramienta = seleccionables
    if cliente == "opencode":
        destinos_herramienta = propios | {
            clave for clave in base_nativa if adaptador["roles"][clave]["mode"] in ("subagent", "all")
        }
    asignaciones = {rol: activos.get(clave) for rol, clave in efectiva["roles"].items()}
    flujos = componer_flujos(efectiva, activos, seleccionables, cliente, catalogo, adaptador)
    principal = next(nombre for nombre, rol in catalogo["roles"].items() if rol["funcion"] == "principal")
    grafo, roles_pendientes = delegaciones(efectiva, catalogo, textos, cliente, seleccionables,
                                    destinos_herramienta, flujos, principal, publicar)

    materializables = base_nativa | {clave for clave in propios if "referencia" not in agentes[clave]["perfil"]}
    actores_directos = {
        efectiva["roles"][flujo["rol"]] for flujo in flujos.values() if flujo["modo"] == "directo"
    }
    modelos = resolver_modelos(cliente, agentes, activos, materializables, configuracion["restricciones"],
                               entradas_modelos or {}, autorizaciones, grafo, actores_directos)
    campos_modelos = {nombre: informe["emitido"] for nombre, informe in modelos.items()}
    archivos = renderizar(catalogo, textos, cliente, adaptador, asignaciones=asignaciones, flujos=flujos,
                          agentes_paquete=activos.keys(), terminal=acciones["terminal"],
                          delegacion=acciones["delegacion"], publicacion=publicar,
                          roles_pendientes=roles_pendientes, modelos=campos_modelos)
    referencias = {}
    for clave, nombre in activos.items():
        perfil = agentes[clave].get("perfil")
        if perfil is None:
            continue
        if "referencia" in perfil:
            referencias[clave] = nombre
            continue
        destinos_declarados = [activos[otro] for otro in perfil.get("delega", ())]
        destino, contenido = perfil_nativo(cliente, nombre, perfil, destinos_declarados, acciones, publicar,
                                           campos_modelos[clave])
        archivos[destino] = contenido
    return {
        "version": 1,
        "cliente": cliente,
        "version_cliente_probada": adaptador["version_probada"],
        "configuracion": efectiva,
        "procedencia": procedencia,
        "restricciones": configuracion["restricciones"],
        "asignaciones": asignaciones,
        "flujos": flujos,
        "modelos": modelos,
        "delegaciones_pendientes": {flujo: sorted(roles) for flujo, roles in roles_pendientes.items()},
        "referencias_host": referencias,
        "verificacion_referencias": "inventario_declarado" if inventario is not None else "sin_inventario",
        "archivos": {ruta: {"contenido": datos, "sha256": hashlib.sha256(datos.encode("utf-8")).hexdigest()}
                     for ruta, datos in sorted(archivos.items())},
    }
