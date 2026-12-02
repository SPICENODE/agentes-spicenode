"""Resuelve la configuración de SPICENODE, sin ejecutar acciones del cliente."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
from dataclasses import dataclass

PAQUETE = Path(__file__).resolve().parents[1]
VERSION = 1
AUSENTE = object()
CLIENTES = ("opencode", "claude", "codex")
ACCIONES = ("terminal", "delegacion", "publicacion")
DETALLES = ("lite", "normal", "ultra", "off")
IDENTIFICADOR = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
NOMBRE_NATIVO = r"[A-Za-z][A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)*"
ALCANCE = r"[A-Za-z0-9._*-]+(?:/[A-Za-z0-9._*-]+)*"
CAPACIDADES_AGENTE = ("lectura", "edicion", "terminal", "delegacion", "web")
RESERVADOS_WINDOWS = {"con", "prn", "aux", "nul",
                      *(f"{prefijo}{numero}" for prefijo in ("com", "lpt") for numero in range(1, 10))}
MODELO = r"[A-Za-z0-9][A-Za-z0-9._:/-]*"
VARIANTE = r"[A-Za-z0-9][A-Za-z0-9._-]*"
NIVELES_ESFUERZO = ("none", "minimal", "low", "medium", "high", "xhigh", "max", "ultra")
NIVELES_VERBOSIDAD = ("low", "medium", "high")
CONDICIONES_ALTERNATIVA = ("no_disponible", "limite", "error_transitorio")
OPCIONES_MODELO = {"esfuerzo": NIVELES_ESFUERZO, "verbosidad": NIVELES_VERBOSIDAD, "variante": None}
IDIOMA = r"[a-z]{2,3}(?:-[A-Z]{2})?"
REFERENCIAS = {"env": r"[A-Z_][A-Z0-9_]*", "keychain": r"[A-Za-z0-9][A-Za-z0-9._-]*"}
CAMPOS_PREFERENCIAS = {"idioma", "detalle", "agentes", "roles", "flujos", "politicas"}
CAMPOS_POLITICA = {"acciones", "agentes_permitidos", "flujos_permitidos", "proveedores_permitidos"}


class ErrorConfiguracion(ValueError):
    """Diagnóstico con procedencia y ruta, sin valores de entrada."""


def error(ruta, mensaje):
    raise ErrorConfiguracion(f"{ruta}: {mensaje}")


class ParesJSON(list):
    """Mantiene las claves duplicadas hasta poder diagnosticarlas con su ruta."""


def campos_publicos(catalogo):
    campos = (CAMPOS_PREFERENCIAS | CAMPOS_POLITICA | set(CLIENTES) | set(ACCIONES)
              | {"version", "tipo", "comun", "clientes", "activo", "modelo", "proveedor", "id",
                 "credencial", "nombre", "roles", "comandos", "skills", "perfil", "instrucciones",
                                  "descripcion", "alcance", "capacidades", "delega", "referencia", "cliente",
                 "opciones", "esfuerzo", "verbosidad", "variante", "alternativa", "condiciones", "max_intentos",
                 "heredado", "modelos", "disponible", "estado_credencial", "origen", "referencias", "ejecucion"})
    if catalogo is not None:
        campos.update(catalogo.agentes)
        campos.update(catalogo.flujos)
    return campos


def validar_estructura_json(valor, ruta, campos):
    if isinstance(valor, ParesJSON):
        salida = {}
        for indice, (clave, dato) in enumerate(valor):
            campo = f"{ruta}.{clave}" if clave in campos else f"{ruta}.<clave-desconocida>[{indice}]"
            if clave in salida:
                error(campo, "el JSON contiene una clave duplicada")
            salida[clave] = validar_estructura_json(dato, campo, campos)
        return salida
    if isinstance(valor, list):
        return [validar_estructura_json(dato, f"{ruta}[{indice}]", campos) for indice, dato in enumerate(valor)]
    if isinstance(valor, float) and not math.isfinite(valor):
        error(ruta, "el JSON contiene un número no finito")
    return valor


def validar_archivo(datos, fuente):
    raiz = f"{fuente}:$"
    if not stat.S_ISREG(datos.st_mode):
        error(raiz, "se requiere un archivo regular sin enlaces simbólicos")
    if datos.st_nlink != 1:
        if fuente == "usuario":
            error(raiz, "se requiere un archivo privado sin enlaces duros")
        if fuente in ("politica-host", "politica-admin", "inventario-host", "inventario-modelos", "observacion-modelos"):
            error(raiz, "se requiere un archivo externo sin enlaces duros")


def abrir_configuracion(archivo, fuente, *, opcional=False):
    raiz = f"{fuente}:$"
    try:
        anterior = archivo.lstat()
    except FileNotFoundError:
        if opcional:
            return AUSENTE
        error(raiz, "falta el archivo indicado")
    except OSError:
        error(raiz, "no se pudo comprobar el archivo")
    validar_archivo(anterior, fuente)

    def abrir(ruta, flags):
        flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        descriptor = os.open(ruta, flags)
        try:
            abierto = os.fstat(descriptor)
            validar_archivo(abierto, fuente)
            actual = archivo.lstat()
            validar_archivo(actual, fuente)
            if not os.path.samestat(anterior, abierto) or not os.path.samestat(abierto, actual):
                error(raiz, "el archivo cambió antes de la lectura")
        except BaseException:
            os.close(descriptor)
            raise
        return descriptor

    try:
        return open(archivo, encoding="utf-8", opener=abrir)
    except OSError:
        error(raiz, "no se pudo abrir el archivo de configuración")


def leer_json(archivo, fuente, *, opcional=False, catalogo=None):
    raiz = f"{fuente}:$"
    entrada = abrir_configuracion(archivo, fuente, opcional=opcional)
    if entrada is AUSENTE:
        return AUSENTE
    try:
        with entrada:
            texto = entrada.read()
            validar_archivo(os.fstat(entrada.fileno()), fuente)
    except (OSError, UnicodeError):
        error(raiz, "no se pudo leer un archivo UTF-8")
    try:
        documento = json.loads(texto, object_pairs_hook=ParesJSON)
    except json.JSONDecodeError as fallo:
        error(raiz, f"JSON inválido en línea {fallo.lineno}, columna {fallo.colno}")
    except RecursionError:
        error(raiz, "JSON demasiado anidado")
    except ValueError:
        # El caso de enteros enormes de json.loads no pertenece al contrato.
        error(raiz, "número JSON fuera del dominio admitido")
    try:
        return validar_estructura_json(documento, raiz, campos_publicos(catalogo))
    except RecursionError:
        error(raiz, "JSON demasiado anidado")


def objeto(valor, ruta, *, permitidas, requeridas=()):
    if not isinstance(valor, dict):
        error(ruta, "se esperaba un objeto")
    if valor.keys() - set(permitidas):
        error(f"{ruta}.<clave-desconocida>", "clave desconocida o no delegada")
    for nombre in sorted(requeridas):
        if nombre not in valor:
            error(f"{ruta}.{nombre}", "campo obligatorio")


def booleano(valor, ruta):
    if type(valor) is not bool:
        error(ruta, "se esperaba un booleano")


def texto_formato(valor, ruta, formato, *, maximo=128):
    if not isinstance(valor, str) or len(valor) > maximo or not re.fullmatch(formato, valor):
        error(ruta, "identificador con formato inválido")


def lista_limitada(valor, ruta, conocidos=None, *, formato=IDENTIFICADOR, normalizar=str):
    if not isinstance(valor, list):
        error(ruta, "se esperaba una lista de identificadores")
    vistos = set()
    for indice, nombre in enumerate(valor):
        campo = f"{ruta}[{indice}]"
        texto_formato(nombre, campo, formato)
        if conocidos is not None and nombre not in conocidos:
            error(campo, "identificador ausente del catálogo")
        identidad = normalizar(nombre)
        if identidad in vistos:
            error(campo, "identificador duplicado")
        vistos.add(identidad)


def validar_referencia_credencial(referencia, ruta):
    objeto(referencia, ruta, permitidas=("tipo", "nombre"), requeridas=("tipo", "nombre"))
    tipo = referencia["tipo"]
    if not isinstance(tipo, str) or tipo not in REFERENCIAS:
        error(f"{ruta}.tipo", "tipo de referencia no admitido")
    texto_formato(referencia["nombre"], f"{ruta}.nombre", REFERENCIAS[tipo])


def validar_identidad_modelo(modelo, ruta):
    for campo, formato in (("proveedor", IDENTIFICADOR), ("id", MODELO)):
        if campo not in modelo:
            error(f"{ruta}.{campo}", "campo obligatorio")
        texto_formato(modelo[campo], f"{ruta}.{campo}", formato)
    if "://" in modelo["id"]:
        error(f"{ruta}.id", "indica un identificador de modelo del cliente")


def validar_opciones_modelo(opciones, ruta):
    objeto(opciones, ruta, permitidas=OPCIONES_MODELO)
    for campo, valor in opciones.items():
        dominio = OPCIONES_MODELO[campo]
        if dominio is None:
            texto_formato(valor, f"{ruta}.{campo}", VARIANTE)
        elif valor not in dominio:
            error(f"{ruta}.{campo}", "valor de opción no admitido")


def validar_modelo(valor, ruta):
    if valor is None:
        return
    objeto(valor, ruta, permitidas=("proveedor", "id", "credencial", "opciones", "alternativa"))
    if "proveedor" in valor or "id" in valor or "credencial" in valor:
        validar_identidad_modelo(valor, ruta)
    elif not valor:
        error(ruta, "indica null para heredar o configura una opción")
    if "credencial" in valor:
        validar_referencia_credencial(valor["credencial"], f"{ruta}.credencial")
    if "opciones" in valor:
        validar_opciones_modelo(valor["opciones"], f"{ruta}.opciones")
        if "esfuerzo" in valor["opciones"] and "variante" in valor["opciones"]:
            error(f"{ruta}.opciones", "elige esfuerzo o variante, no ambos")
    if "alternativa" in valor:
        alterna = valor["alternativa"]
        campo = f"{ruta}.alternativa"
        claves = ("proveedor", "id", "condiciones", "max_intentos")
        objeto(alterna, campo, permitidas=claves, requeridas=claves)
        validar_identidad_modelo(alterna, campo)
        lista_limitada(alterna["condiciones"], f"{campo}.condiciones", CONDICIONES_ALTERNATIVA,
                       formato=r"[a-z]+(?:_[a-z]+)*")
        if not alterna["condiciones"]:
            error(f"{campo}.condiciones", "indica al menos una condición")
        if type(alterna["max_intentos"]) is not int or alterna["max_intentos"] != 1:
            error(f"{campo}.max_intentos", "se admite un único intento alternativo")


def validar_nombre_nativo(valor, ruta):
    texto_formato(valor, ruta, NOMBRE_NATIVO)
    if valor.casefold() in RESERVADOS_WINDOWS:
        error(ruta, "nombre de archivo reservado")


def validar_perfil_agente(perfil, ruta):
    if isinstance(perfil, dict) and "referencia" in perfil:
        objeto(perfil, ruta, permitidas=("referencia",))
        validar_nombre_nativo(perfil["referencia"], f"{ruta}.referencia")
        return
    objeto(perfil, ruta, permitidas=("nombre", "descripcion", "instrucciones", "alcance", "capacidades", "delega"),
           requeridas=("descripcion", "instrucciones"))
    if "nombre" in perfil:
        validar_nombre_nativo(perfil["nombre"], f"{ruta}.nombre")
    for campo, maximo in (("descripcion", 240), ("instrucciones", 16000)):
        valor = perfil[campo]
        controles = "\n\t" if campo == "instrucciones" else ""
        if (not isinstance(valor, str) or not valor.strip() or len(valor) > maximo
                or any((ord(letra) < 32 and letra not in controles) or caracter_no_admitido(letra) for letra in valor)):
            error(f"{ruta}.{campo}", "texto vacío, demasiado largo o con caracteres de control")
    if "alcance" in perfil:
        lista_limitada(perfil["alcance"], f"{ruta}.alcance", formato=ALCANCE)
        for indice, patron in enumerate(perfil["alcance"]):
            if any(parte in (".", "..") for parte in patron.split("/")):
                error(f"{ruta}.alcance[{indice}]", "se requiere un patrón relativo al proyecto")
    if "capacidades" in perfil:
        lista_limitada(perfil["capacidades"], f"{ruta}.capacidades", CAPACIDADES_AGENTE)
        if not perfil["capacidades"]:
            error(f"{ruta}.capacidades", "se requiere al menos una capacidad")
    if "delega" in perfil:
        lista_limitada(perfil["delega"], f"{ruta}.delega")


def caracter_no_admitido(letra):
    entero = ord(letra)
    return 127 <= entero < 160 or 0xD800 <= entero <= 0xDFFF


def nombre_nativo(nombre, agente):
    perfil = agente.get("perfil", {})
    return perfil.get("referencia", perfil.get("nombre", nombre))


@dataclass(frozen=True)
class Catalogo:
    agentes: tuple[str, ...]
    flujos: tuple[str, ...]


def validar_preferencias(bloque, ruta, catalogo):
    objeto(bloque, ruta, permitidas=CAMPOS_PREFERENCIAS)
    if "idioma" in bloque:
        texto_formato(bloque["idioma"], f"{ruta}.idioma", IDIOMA)
    if "detalle" in bloque and bloque["detalle"] not in DETALLES:
        error(f"{ruta}.detalle", "nivel de detalle no admitido")
    agentes = bloque.get("agentes", {})
    if not isinstance(agentes, dict):
        error(f"{ruta}.agentes", "se esperaba un objeto")
    for indice, (nombre, ajustes) in enumerate(agentes.items()):
        campo = f"{ruta}.agentes.{nombre}" if nombre in catalogo.agentes else f"{ruta}.agentes.<clave-desconocida>[{indice}]"
        texto_formato(nombre, campo, IDENTIFICADOR)
        validar_nombre_nativo(nombre, campo)
        objeto(ajustes, campo, permitidas=("activo", "modelo", "perfil"))
        if "perfil" in ajustes:
            if nombre in catalogo.agentes:
                error(f"{campo}.perfil", "usa una identidad distinta para definir un perfil propio")
            validar_perfil_agente(ajustes["perfil"], f"{campo}.perfil")
        if "activo" in ajustes:
            booleano(ajustes["activo"], f"{campo}.activo")
        if "modelo" in ajustes:
            validar_modelo(ajustes["modelo"], f"{campo}.modelo")
    roles = bloque.get("roles", {})
    objeto(roles, f"{ruta}.roles", permitidas=catalogo.agentes)
    for rol, agente in roles.items():
        if agente is not None:
            texto_formato(agente, f"{ruta}.roles.{rol}", IDENTIFICADOR)
    flujos = bloque.get("flujos", {})
    objeto(flujos, f"{ruta}.flujos", permitidas=catalogo.flujos)
    for nombre, activo in flujos.items():
        booleano(activo, f"{ruta}.flujos.{nombre}")
    acciones = bloque.get("politicas", {})
    objeto(acciones, f"{ruta}.politicas", permitidas=ACCIONES)
    for accion, permiso in acciones.items():
        booleano(permiso, f"{ruta}.politicas.{accion}")


def validar_politica(bloque, ruta, catalogo):
    objeto(bloque, ruta, permitidas=CAMPOS_POLITICA)
    acciones = bloque.get("acciones", {})
    objeto(acciones, f"{ruta}.acciones", permitidas=ACCIONES)
    for accion, permiso in acciones.items():
        booleano(permiso, f"{ruta}.acciones.{accion}")
    if "agentes_permitidos" in bloque:
        lista_limitada(bloque["agentes_permitidos"], f"{ruta}.agentes_permitidos",
                       formato=NOMBRE_NATIVO, normalizar=str.casefold)
    for campo, conocidos in (("flujos_permitidos", catalogo.flujos), ("proveedores_permitidos", None)):
        if campo in bloque:
            lista_limitada(bloque[campo], f"{ruta}.{campo}", conocidos)


def validar_documento(documento, fuente, tipo, catalogo):
    raiz = f"{fuente}:$"
    objeto(documento, raiz, permitidas=("version", "tipo", "comun", "clientes"), requeridas=("version", "tipo"))
    if type(documento["version"]) is not int or documento["version"] != VERSION:
        error(f"{raiz}.version", "versión incompatible; se requiere migración explícita")
    if documento["tipo"] != tipo:
        error(f"{raiz}.tipo", f"se esperaba un documento de {tipo}")
    validar = validar_politica if tipo == "politica" else validar_preferencias
    if "comun" in documento:
        validar(documento["comun"], f"{raiz}.comun", catalogo)
    clientes = documento.get("clientes", {})
    objeto(clientes, f"{raiz}.clientes", permitidas=CLIENTES)
    for nombre, bloque in clientes.items():
        validar(bloque, f"{raiz}.clientes.{nombre}", catalogo)


def bloques(documento, cliente, fuente):
    if "comun" in documento:
        yield f"{fuente}:$.comun", documento["comun"]
    if cliente in documento.get("clientes", {}):
        yield f"{fuente}:$.clientes.{cliente}", documento["clientes"][cliente]


def aplicar_preferencias(efectiva, procedencia, origen, bloque):
    cambios = [(nombre, (), bloque[nombre]) for nombre in ("idioma", "detalle") if nombre in bloque]
    for grupo in ("flujos", "politicas", "roles"):
        cambios.extend((grupo, (nombre,), valor) for nombre, valor in bloque.get(grupo, {}).items())
    for nombre, agente in bloque.get("agentes", {}).items():
        if nombre not in efectiva["agentes"]:
            efectiva["agentes"][nombre] = {"activo": True, "modelo": None}
            for campo in efectiva["agentes"][nombre]:
                procedencia[f"agentes.{nombre}.{campo}"] = {
                    "preferencia": f"paquete:contrato.agentes.{campo}", "restricciones": [],
                }
        cambios.extend(("agentes", (nombre, campo), valor) for campo, valor in agente.items())

    for campo, niveles, valor in cambios:
        destino = efectiva
        ruta = ".".join((campo, *niveles))
        claves = (campo, *niveles)
        for nivel in claves[:-1]:
            destino = destino[nivel]
        for hoja_anterior in hojas(destino.get(claves[-1]), ruta):
            procedencia.pop(hoja_anterior, None)
        destino[claves[-1]] = valor
        for hoja in hojas(valor, ruta):
            procedencia[hoja] = {"preferencia": f"{origen}.{hoja}", "restricciones": []}


def hojas(valor, ruta):
    if isinstance(valor, dict):
        for clave, campo in valor.items():
            yield from hojas(campo, f"{ruta}.{clave}")
    else:
        yield ruta


def restringir(efectiva, procedencia, politicas):
    acciones = dict.fromkeys(ACCIONES, True)
    listas = dict.fromkeys(("agentes_permitidos", "flujos_permitidos", "proveedores_permitidos"))
    for origen, politica in politicas:
        for nombre, permiso in politica.get("acciones", {}).items():
            if not permiso:
                acciones[nombre] = False
                efectiva["politicas"][nombre] = False
                procedencia[f"politicas.{nombre}"]["restricciones"].append(f"{origen}.acciones.{nombre}")
        agentes_permitidos = politica.get("agentes_permitidos")
        permitidos_por_identidad = (None if agentes_permitidos is None else set(map(str.casefold, agentes_permitidos)))
        for campo, acumulado in listas.items():
            if campo in politica:
                permitidos = permitidos_por_identidad if campo == "agentes_permitidos" else set(politica[campo])
                listas[campo] = permitidos if acumulado is None else acumulado & permitidos
        for nombre, agente in efectiva["agentes"].items():
            identidades = {nombre.casefold(), nombre_nativo(nombre, agente).casefold()}
            if permitidos_por_identidad is not None and not identidades.issubset(permitidos_por_identidad):
                agente["activo"] = False
                procedencia[f"agentes.{nombre}.activo"]["restricciones"].append(f"{origen}.agentes_permitidos")
            modelo = agente["modelo"]
            if modelo is not None and "proveedores_permitidos" in politica:
                for sufijo, solicitud in (("", modelo), (".alternativa", modelo.get("alternativa", {}))):
                    if "proveedor" in solicitud and solicitud["proveedor"] not in politica["proveedores_permitidos"]:
                        ruta = f"agentes.{nombre}.modelo{sufijo}.proveedor"
                        error(procedencia[ruta]["preferencia"], f"proveedor fuera de {origen}.proveedores_permitidos")
        for nombre in efectiva["flujos"]:
            if "flujos_permitidos" in politica and nombre not in politica["flujos_permitidos"]:
                efectiva["flujos"][nombre] = False
                procedencia[f"flujos.{nombre}"]["restricciones"].append(f"{origen}.flujos_permitidos")
    return {"acciones": acciones, **{campo: sorted(valor) if valor is not None else None
                                     for campo, valor in listas.items()}}


def resolver(cliente, catalogo, preferencias, politicas):
    if cliente not in CLIENTES:
        error("ejecucion:$.cliente", "cliente no admitido")
    efectiva = {
        "agentes": {nombre: {"activo": True, "modelo": None} for nombre in catalogo.agentes},
        "flujos": dict.fromkeys(catalogo.flujos, True),
        "roles": {nombre: nombre for nombre in catalogo.agentes},
        "politicas": {},
    }
    rutas_base = (ruta.removeprefix("$.") for ruta in hojas(efectiva, "$"))
    procedencia = {ruta: {"preferencia": f"paquete:catalogo.{ruta}", "restricciones": []}
                   for ruta in rutas_base}
    for fuente, documento in preferencias:
        validar_documento(documento, fuente, "preferencias", catalogo)
        for origen, bloque in bloques(documento, cliente, fuente):
            aplicar_preferencias(efectiva, procedencia, origen, bloque)
        if fuente == "paquete":
            for nombre in ("idioma", "detalle"):
                if nombre not in efectiva:
                    error(f"paquete:$.comun.{nombre}", "faltan valores por defecto")
            if efectiva["politicas"].keys() != set(ACCIONES):
                error("paquete:$.comun.politicas", "faltan valores por defecto")

    for nombre, agente in efectiva["agentes"].items():
        if nombre not in catalogo.agentes and "perfil" not in agente:
            error("configuracion:$.agentes", "agente personalizado sin perfil para este cliente")
    for rol, agente in efectiva["roles"].items():
        if agente is not None and agente not in efectiva["agentes"]:
            error(procedencia[f"roles.{rol}"]["preferencia"], "agente asignado inexistente en este cliente")

    limites = []
    for fuente, documento in politicas:
        validar_documento(documento, fuente, "politica", catalogo)
        limites.extend(bloques(documento, cliente, fuente))
    restricciones = restringir(efectiva, procedencia, limites)
    restricciones["fuentes"] = [fuente for fuente, _ in politicas]
    return {"version": VERSION, "cliente": cliente, "configuracion": efectiva,
            "procedencia": procedencia, "restricciones": restricciones}


def raiz_proyecto(proyecto):
    try:
        ruta = proyecto.resolve(strict=True)
        if ruta.is_dir():
            return ruta
    except (OSError, RuntimeError):
        pass
    error("proyecto:$", "la raíz del proyecto debe ser un directorio accesible")


def repositorios_ancestros(ruta):
    for directorio in (ruta, *ruta.parents):
        marcador = directorio / ".git"
        if marcador.exists() or marcador.is_symlink():
            yield directorio


def ruta_privada(proyecto, almacen):
    try:
        base = almacen.resolve()
        if base.is_relative_to(proyecto) or next(repositorios_ancestros(base), None) is not None:
            error("usuario:$", "el almacén privado debe estar fuera del proyecto y de cualquier repositorio Git")
        identidad = hashlib.sha256(os.path.normcase(str(proyecto)).encode("utf-8")).hexdigest()
        ruta = base / f"{identidad}.json"
        if ruta.resolve() != ruta:
            error("usuario:$", "la ruta del archivo privado no puede ser un enlace")
        return ruta
    except (OSError, RuntimeError):
        error("usuario:$", "no se pudo resolver el almacén privado")


def documento_externo(archivo, proyecto, fuente, *, catalogo=None):
    try:
        origen = archivo.parent.resolve() / archivo.name
        if origen.is_relative_to(proyecto) or any(
            origen.is_relative_to(repo) for repo in repositorios_ancestros(proyecto)
        ):
            error(f"{fuente}:$", "el archivo debe proceder de fuera del proyecto")
    except (OSError, RuntimeError):
        error(f"{fuente}:$", "no se pudo resolver el archivo externo")
    return leer_json(origen, fuente, catalogo=catalogo)


def politica_externa(archivo, proyecto, fuente, *, catalogo=None):
    return documento_externo(archivo, proyecto, fuente, catalogo=catalogo)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    opciones = parser.add_subparsers(dest="operacion", required=True)
    for nombre in ("resolver", "ruta-privada", "plan-agentes"):
        subparser = opciones.add_parser(nombre)
        subparser.add_argument("--proyecto", type=Path, default=Path.cwd())
        subparser.add_argument("--directorio-privado", type=Path, help="almacén privado; por omisión se usa el del usuario")
        if nombre != "ruta-privada":
            subparser.add_argument("--cliente", required=True, choices=CLIENTES)
            subparser.add_argument("--ejecucion", type=Path, help="documento de preferencias para esta ejecución")
            subparser.add_argument("--politica-host", type=Path, help="política suministrada por el host invocador")
            subparser.add_argument("--politica-admin", type=Path, help="política suministrada por el administrador")
        if nombre == "plan-agentes":
            subparser.add_argument("--inventario-host", type=Path, help="inventario declarativo del invocador")
            subparser.add_argument("--inventario-modelos", type=Path, help="inventario estático del invocador")
            subparser.add_argument("--observacion-modelos", type=Path, help="evidencia de ejecución aportada por el host")
            subparser.add_argument("--autorizar-alternativa", action="append", default=[],
                                   help="AGENTE=PROVEEDOR/ID@CONDICIONES para un solo intento alternativo")
    args = parser.parse_args(argv)
    try:
        proyecto = raiz_proyecto(args.proyecto)
        almacen = args.directorio_privado
        if almacen is None:
            almacen = Path.home() / ".spicenode" / "configuracion" / "proyectos"
        privada = ruta_privada(proyecto, almacen)
        if args.operacion == "ruta-privada":
            existente = abrir_configuracion(privada, "usuario", opcional=True)
            if existente is not AUSENTE:
                existente.close()
            print(privada)
            return 0
        datos_catalogo = leer_json(PAQUETE / "metodo/catalogo.json", "paquete")
        catalogo = Catalogo(tuple(sorted(datos_catalogo["roles"])), tuple(sorted(datos_catalogo["comandos"])))
        preferencias = [("paquete", leer_json(PAQUETE / "config/predeterminados.json", "paquete", catalogo=catalogo))]
        for fuente, archivo, opcional in (("proyecto", proyecto / ".spicenode.json", True),
                                          ("usuario", privada, True), ("ejecucion", args.ejecucion, False)):
            if archivo is not None:
                documento = leer_json(archivo, fuente, opcional=opcional, catalogo=catalogo)
                if documento is not AUSENTE:
                    preferencias.append((fuente, documento))
        politicas = [(fuente, politica_externa(archivo, proyecto, fuente, catalogo=catalogo))
                     for fuente, archivo in (("politica-host", args.politica_host), ("politica-admin", args.politica_admin))
                     if archivo is not None]
        salida = resolver(args.cliente, catalogo, preferencias, politicas)
        if args.operacion == "plan-agentes":
            sys.dont_write_bytecode = True
            if __package__:
                from .perfiles_agentes import planificar
            else:
                from perfiles_agentes import planificar
            inventario = None
            if args.inventario_host is not None:
                inventario = documento_externo(args.inventario_host, proyecto, "inventario-host", catalogo=catalogo)
                if inventario is None:
                    error("inventario-host:$", "se esperaba un objeto")
            entradas_modelos = {}
            for fuente, archivo in (("inventario-modelos", args.inventario_modelos),
                                    ("observacion-modelos", args.observacion_modelos)):
                if archivo is not None:
                    datos = documento_externo(archivo, proyecto, fuente, catalogo=catalogo)
                    if datos is None:
                        error(f"{fuente}:$", "se esperaba un objeto")
                    entradas_modelos[fuente] = datos
            try:
                salida = planificar(PAQUETE, salida, inventario, entradas_modelos, args.autorizar_alternativa)
            except ValueError as fallo:
                error("plan", str(fallo))
    except ErrorConfiguracion as fallo:
        print(f"Error: {fallo}", file=sys.stderr)
        return 2
    print(json.dumps(salida, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
