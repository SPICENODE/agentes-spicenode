"""Selecciona modelos del inventario aportado y prepara campos nativos, sin ejecutar el host."""

from graphlib import TopologicalSorter

if __package__:
    from .configuracion import (OPCIONES_MODELO, VARIANTE, booleano, error, lista_limitada,
                                objeto, texto_formato, validar_identidad_modelo,
                                validar_opciones_modelo, validar_referencia_credencial)
else:
    from configuracion import (OPCIONES_MODELO, VARIANTE, booleano, error, lista_limitada,
                               objeto, texto_formato, validar_identidad_modelo,
                               validar_opciones_modelo, validar_referencia_credencial)

CAMPOS_NATIVOS = {
    "opencode": {"variante": "model"},
    "claude": {"esfuerzo": "effort"},
    "codex": {"esfuerzo": "model_reasoning_effort", "verbosidad": "model_verbosity"},
}
ESFUERZO_CLAUDE = ("low", "medium", "high", "xhigh", "max")
ESTADOS_CREDENCIAL = ("disponible", "ausente", "no_requerida")


def identidad(modelo):
    return modelo["proveedor"], modelo["id"]


def validar_cabecera(documento, ruta, cliente, campos, requeridos):
    objeto(documento, ruta, permitidas={"version", "cliente", *campos},
           requeridas={"version", "cliente", *requeridos})
    if type(documento["version"]) is not int or documento["version"] != 1:
        error(f"{ruta}.version", "versión incompatible")
    if documento["cliente"] != cliente:
        error(f"{ruta}.cliente", "el documento corresponde a otro cliente")


def validar_seleccion(modelo, ruta, *, opciones=False):
    claves = {"proveedor", "id"}
    objeto(modelo, ruta, permitidas=claves | ({"opciones"} if opciones else set()), requeridas=claves)
    validar_identidad_modelo(modelo, ruta)
    if "opciones" in modelo:
        validar_opciones_modelo(modelo["opciones"], f"{ruta}.opciones")


def leer_inventario(documento, cliente, referencias):
    if documento is None:
        return None, None, {}
    raiz = "inventario-modelos:$"
    validar_cabecera(documento, raiz, cliente, ("modelos", "heredado", "referencias"), ("modelos",))
    heredado = documento.get("heredado")
    if "heredado" in documento:
        validar_seleccion(heredado, f"{raiz}.heredado")
    externas = documento.get("referencias", {})
    objeto(externas, f"{raiz}.referencias", permitidas=referencias)
    for nombre, modelo in externas.items():
        validar_seleccion(modelo, f"{raiz}.referencias.{nombre}")

    fichas = documento["modelos"]
    if not isinstance(fichas, list):
        error(f"{raiz}.modelos", "se esperaba una lista de modelos")
    catalogo = {}
    obligatorios = {"proveedor", "id", "disponible", "estado_credencial"}
    for indice, ficha in enumerate(fichas):
        campo = f"{raiz}.modelos[{indice}]"
        objeto(ficha, campo, permitidas=obligatorios | {"origen", "opciones", "credencial"}, requeridas=obligatorios)
        validar_identidad_modelo(ficha, campo)
        clave = identidad(ficha)
        if clave in catalogo:
            error(campo, "el proveedor y modelo ya figuran en el inventario")
        booleano(ficha["disponible"], f"{campo}.disponible")
        if ficha["estado_credencial"] not in ESTADOS_CREDENCIAL:
            error(f"{campo}.estado_credencial", "estado no admitido")
        if "credencial" in ficha:
            validar_referencia_credencial(ficha["credencial"], f"{campo}.credencial")
            if ficha["estado_credencial"] == "no_requerida":
                error(f"{campo}.credencial", "la referencia requiere un estado de credencial aplicable")
        if "origen" in ficha and ficha["origen"] not in ("local", "remoto"):
            error(f"{campo}.origen", "origen no admitido")
        opciones = ficha.get("opciones", {})
        objeto(opciones, f"{campo}.opciones", permitidas=OPCIONES_MODELO)
        for nombre, valores in opciones.items():
            lista_limitada(valores, f"{campo}.opciones.{nombre}", OPCIONES_MODELO[nombre], formato=VARIANTE)
        catalogo[clave] = ficha
    return catalogo, heredado, externas


def leer_observacion(documento, cliente, activos):
    if documento is None:
        return {}, None
    raiz = "observacion-modelos:$"
    campos = ("ejecucion", "agentes")
    validar_cabecera(documento, raiz, cliente, campos, campos)
    texto_formato(documento["ejecucion"], f"{raiz}.ejecucion", VARIANTE)
    observados = documento["agentes"]
    objeto(observados, f"{raiz}.agentes", permitidas=activos.values())
    for nombre, observado in observados.items():
        validar_seleccion(observado, f"{raiz}.agentes.{nombre}", opciones=True)
    return observados, documento["ejecucion"]


def validar_proveedor(modelo, permitidos, ruta):
    if permitidos is not None and modelo["proveedor"] not in permitidos:
        error(f"{ruta}.proveedor", "el proveedor está excluido por la política obligatoria")


def verificar_disponibilidad(solicitud, catalogo, ruta, *, referencia=None):
    if catalogo is None:
        error(ruta, "indica --inventario-modelos con el catálogo disponible en el cliente")
    ficha = catalogo.get(identidad(solicitud))
    if ficha is None:
        error(ruta, "el proveedor o modelo no figura en el inventario del cliente")
    if ficha["estado_credencial"] == "ausente":
        error(f"{ruta}.credencial", "configura una credencial en el cliente y actualiza el inventario")
    if not ficha["disponible"]:
        error(ruta, "el inventario indica falta de acceso; comprueba el permiso o catálogo del cliente")
    if referencia is not None and ficha.get("credencial") != referencia:
        error(f"{ruta}.credencial", "la referencia no coincide con la credencial configurada en el cliente")
    return ficha


def campos_nativos(cliente, seleccion, opciones, ficha, heredado, ruta):
    campos = {}
    if seleccion is not None:
        proveedor, modelo = identidad(seleccion)
        if cliente == "opencode":
            campos["model"] = f"{proveedor}/{modelo}"
        else:
            if heredado is None or proveedor != heredado["proveedor"]:
                error(f"{ruta}.proveedor", "este cliente usa el proveedor de la sesión; configura ese proveedor en el host")
            if cliente == "claude" and modelo == "inherit":
                error(f"{ruta}.id", "este identificador activa la herencia; usa null o un modelo explícito")
            campos["model"] = modelo
    for nombre, valor in opciones.items():
        campo = f"{ruta}.opciones.{nombre}"
        metadato = CAMPOS_NATIVOS[cliente].get(nombre)
        if metadato is None:
            error(campo, f"opción sin campo nativo en {cliente}")
        if nombre == "variante" and seleccion is None:
            error(campo, "OpenCode necesita un modelo explícito para seleccionar una variante")
        if cliente == "claude" and nombre == "esfuerzo" and valor not in ESFUERZO_CLAUDE:
            error(campo, "nivel de esfuerzo no admitido por Claude Code")
        if valor not in ficha.get("opciones", {}).get(nombre, ()):
            error(campo, "el modelo del inventario no declara esta opción")
        if nombre == "variante":
            campos["model"] += f"#{valor}"
        else:
            campos[metadato] = valor
    return campos


def preparar_alternativa(alterna, agente, autorizadas, cliente, catalogo, heredado, permitidos, ruta):
    if alterna is None:
        return None
    validar_proveedor(alterna, permitidos, ruta)
    proveedor, modelo = identidad(alterna)
    condiciones = ",".join(sorted(alterna["condiciones"]))
    autorizacion = f"{agente}={proveedor}/{modelo}@{condiciones}"
    if autorizacion not in autorizadas:
        error(ruta, "requiere --autorizar-alternativa AGENTE=PROVEEDOR/ID@CONDICIONES del invocador")
    autorizadas.remove(autorizacion)
    ficha = verificar_disponibilidad(alterna, catalogo, ruta)
    return {**alterna, "emitible": campos_nativos(cliente, alterna, {}, ficha, heredado, ruta),
            "autorizacion": "invocador", "ejecutada": False}


def seleccionar_identidad(modelo):
    return identidad(modelo) if modelo is not None and "proveedor" in modelo else None


def identidad_publica(clave):
    return {"proveedor": clave[0], "id": clave[1]}


def contextos_de_modelo(agentes, activos, grafo, actores_directos, heredado, externos):
    fijos = {}
    alternativas = {}
    for clave, nombre in activos.items():
        agente = agentes[clave]
        solicitud = agente["modelo"] or {}
        if "referencia" in agente.get("perfil", {}):
            # Un perfil opaco puede fijar su modelo en el host.
            fijos[clave] = {seleccionar_identidad(externos.get(nombre))}
        elif "proveedor" in solicitud:
            fijos[clave] = {identidad(solicitud)}
        if "alternativa" in solicitud:
            alternativas[clave] = {identidad(solicitud["alternativa"])}

    raiz = {seleccionar_identidad(heredado)}
    for directo in actores_directos:
        # Un comando directo puede sustituir el agente de la sesión de OpenCode.
        raiz.update(fijos.get(directo, ()))
        raiz.update(alternativas.get(directo, ()))
    # Una skill reutilizable puede cargarse en cualquiera de los contextos del plan.
    desde_skills = raiz.union(*fijos.values(), *alternativas.values())
    contextos = {"$sesion": raiz, "$skills": desde_skills}
    en_ejecucion = dict(contextos)
    padres = {clave: set() for clave in activos}
    for origen, destinos in grafo.items():
        if origen in activos or origen in contextos:
            for destino in destinos:
                if destino in activos:
                    padres[destino].add(origen)

    for clave in TopologicalSorter(padres).static_order():
        if clave in contextos:
            continue
        modelos = fijos.get(clave)
        if modelos is None:
            # Un agente nativo también puede recibir una llamada directa de la sesión.
            modelos = raiz.union(*(en_ejecucion[padre] for padre in padres[clave]))
        contextos[clave] = modelos
        en_ejecucion[clave] = modelos.union(alternativas.get(clave, ()))
    return contextos


def resolver_modelos(cliente, agentes, activos, materializables, restricciones, entradas, autorizaciones,
                     grafo, actores_directos):
    referencias = {activos[clave] for clave in activos if "referencia" in agentes[clave].get("perfil", {})}
    catalogo, heredado, externos = leer_inventario(entradas.get("inventario-modelos"), cliente, referencias)
    observados, ejecucion = leer_observacion(entradas.get("observacion-modelos"), cliente, activos)
    permitidos = restricciones["proveedores_permitidos"]
    contextos = contextos_de_modelo(agentes, activos, grafo, actores_directos, heredado, externos)
    autorizadas = set(autorizaciones)
    resultados = {}
    for clave, nombre in activos.items():
        ruta = f"configuracion:$.agentes.{clave}.modelo"
        solicitado = agentes[clave]["modelo"]
        if solicitado is not None and clave not in materializables:
            contexto = "perfil existente referenciado" if nombre in referencias else "rol en línea del cliente"
            error(ruta, f"el {contexto} conserva su modelo del host; elimina el ajuste o usa un perfil nativo propio")
        opciones = solicitado.get("opciones", {}) if solicitado is not None else {}
        seleccion = solicitado if solicitado is not None and "proveedor" in solicitado else None
        base = externos.get(nombre) if nombre in referencias else heredado

        if (cliente != "opencode" and nombre in referencias and base is not None
                and (heredado is None or base["proveedor"] != heredado["proveedor"])):
            error(f"inventario-modelos:$.referencias.{nombre}.proveedor",
                  "el perfil referenciado no usa el proveedor de la sesión")
        posibles = contextos[clave]
        if None in posibles and (solicitado is not None or permitidos is not None):
            error(ruta, "falta declarar el modelo heredado o del perfil existente en --inventario-modelos "
                        "para todos los contextos de invocación")
        conocidos = [identidad_publica(modelo) for modelo in sorted(posibles - {None})]
        previsto = conocidos[0] if len(posibles) == 1 and conocidos else None
        fichas = []
        referencia = solicitado.get("credencial") if solicitado is not None else None
        for candidato in conocidos:
            validar_proveedor(candidato, permitidos, ruta)
            fichas.append(verificar_disponibilidad(candidato, catalogo, ruta, referencia=referencia))
        soporte_comun = {"opciones": {
            opcion: set.intersection(*(set(ficha.get("opciones", {}).get(opcion, ())) for ficha in fichas))
            for opcion in opciones
        }}
        emitido = campos_nativos(cliente, seleccion, opciones, soporte_comun, heredado, ruta)
        alterna = preparar_alternativa(
            solicitado.get("alternativa") if solicitado is not None else None,
            clave, autorizadas, cliente, catalogo, heredado, permitidos, f"{ruta}.alternativa",
        )
        observado = observados.get(nombre)
        coincidencia = None
        if observado is not None:
            validar_proveedor(observado, permitidos, f"observacion-modelos:$.agentes.{nombre}")
            observadas = observado.get("opciones", {})
            comparables = opciones.keys() & observadas.keys()
            if any(opciones[opcion] != observadas[opcion] for opcion in comparables):
                coincidencia = False
            elif previsto is not None:
                if identidad(observado) != identidad(previsto):
                    coincidencia = False
                elif opciones.keys() == comparables:
                    coincidencia = True
        resultados[clave] = {
            "solicitado": solicitado,
            "heredado_declarado": previsto if seleccion is None else None,
            "modelos_heredados_declarados": conocidos if seleccion is None else [],
            "origen_declarado": fichas[0].get("origen") if previsto is not None else None,
            "emitido": emitido,
            "alternativa": alterna,
            "efectivo": observado,
            "estado_efectivo": "observacion_aportada" if observado is not None else "no_verificado",
            "ejecucion_observada": ejecucion if observado is not None else None,
            "coincide_con_el_plan": coincidencia,
        }
    if autorizadas:
        error("ejecucion:$.autorizar-alternativa", "hay una autorización que no coincide con ninguna alternativa activa")
    return resultados
