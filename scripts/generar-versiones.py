"""Genera los artefactos versionados del método. Usa --check para solo comprobar."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
from tempfile import NamedTemporaryFile

# Importar el adaptador no debe crear __pycache__ durante --check.
sys.dont_write_bytecode = True
from adaptadores import CLIENTES, renderizar


INVENTARIO = "scripts/artefactos-generados.json"
IDENTIFICADOR = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
REFERENCIA = re.compile(r"references/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.md")


def json_sin_duplicados(pares):
    objeto = {}
    for clave, valor in pares:
        if clave in objeto:
            raise ValueError(f"clave duplicada {clave!r}")
        objeto[clave] = valor
    return objeto


def leer_json(ruta):
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"), object_pairs_hook=json_sin_duplicados)
        if not isinstance(datos, dict):
            raise ValueError("se esperaba un objeto JSON")
        return datos
    except (OSError, ValueError) as error:
        raise ValueError(f"{ruta.name}: {error}") from error


def ruta_segura(raiz, relativa):
    ruta = raiz.joinpath(*PurePosixPath(relativa).parts)
    if ruta.resolve() != ruta:
        raise ValueError(f"{relativa}: la ruta apunta a un enlace o sale del directorio esperado")
    return ruta


def leer_metodo(raiz):
    catalogo = leer_json(ruta_segura(raiz, "metodo/catalogo.json"))
    if (set(catalogo) != {"version", "roles", "comandos", "skills"}
            or type(catalogo["version"]) is not int or catalogo["version"] != 1):
        raise ValueError("catalogo.json: se esperaba un catálogo de versión 1")

    textos = {}
    for familia, campos in (
        ("roles", {"descripcion", "funcion"}),
        ("comandos", {"descripcion", "rol", "uso"}),
        ("skills", {"descripcion", "referencias"}),
    ):
        definiciones = catalogo[familia]
        if not isinstance(definiciones, dict) or not definiciones:
            raise ValueError(f"catalogo.json: {familia} debe ser un objeto no vacío")
        for nombre, definicion in definiciones.items():
            etiqueta = f"catalogo.json:{familia}/{nombre}"
            if not IDENTIFICADOR.fullmatch(nombre) or not isinstance(definicion, dict) or set(definicion) != campos:
                raise ValueError(f"{etiqueta}: identificador o campos inválidos")
            for campo in campos - {"referencias"}:
                valor = definicion[campo]
                if not isinstance(valor, str) or not valor.strip() or "\n" in valor or "\r" in valor:
                    raise ValueError(f"{etiqueta}: {campo} debe ser una línea de texto")
            if familia == "roles" and definicion["funcion"] not in ("principal", "entrevista", "delegado"):
                raise ValueError(f"{etiqueta}: función de rol desconocida")
            if familia == "comandos" and definicion["rol"] not in catalogo["roles"]:
                raise ValueError(f"{etiqueta}: referencia de rol desconocida {definicion['rol']!r}")
            if familia == "skills":
                ruta = f"{familia}/{nombre}/SKILL.md"
                referencias = definicion["referencias"]
                if not isinstance(referencias, list) or not all(
                    isinstance(referencia, str) and REFERENCIA.fullmatch(referencia)
                    for referencia in referencias
                ) or len({referencia.casefold() for referencia in referencias}) != len(referencias):
                    raise ValueError(f"{etiqueta}: referencias inválidas o duplicadas")
                for referencia in referencias:
                    clave = f"{familia}/{nombre}/{referencia}"
                    textos[clave] = leer_texto(raiz, clave)
            else:
                ruta = f"{familia}/{nombre}.md"
            textos[ruta] = leer_texto(raiz, ruta)
            if familia == "skills":
                usadas = set(REFERENCIA.findall(textos[ruta]))
                usadas.update(referencias_tabla(textos[ruta], etiqueta))
                desconocidas = usadas - set(referencias)
                if desconocidas:
                    raise ValueError(f"{etiqueta}: referencias sin declarar: {', '.join(sorted(desconocidas))}")

    funciones = [definicion["funcion"] for definicion in catalogo["roles"].values()]
    if funciones.count("principal") != 1 or funciones.count("entrevista") != 1:
        raise ValueError("catalogo.json: se requiere exactamente un rol principal y uno de entrevista")
    if catalogo["comandos"].keys() & catalogo["skills"].keys():
        raise ValueError("catalogo.json: comando y skill con el mismo identificador")
    return catalogo, textos


def referencias_tabla(texto, etiqueta):
    marcador = "{{plantillas-instrucciones}}"
    if marcador not in texto:
        return set()

    lineas = [linea.strip() for linea in texto.splitlines()]
    if lineas.count(marcador) != 1 or texto.count(marcador) != 1:
        raise ValueError(f"{etiqueta}: se requiere una fila para {marcador}")
    fila_marcador = lineas.index(marcador)
    inicio = fila_marcador
    while inicio > 0 and lineas[inicio - 1].startswith("|"):
        inicio -= 1
    fin = fila_marcador + 1
    while fin < len(lineas) and lineas[fin].startswith("|"):
        fin += 1
    if fila_marcador - inicio < 2 or not re.fullmatch(r"\|(?:\s*:?-+:?\s*\|){2}", lineas[inicio + 1]):
        raise ValueError(f"{etiqueta}: la tabla de plantillas requiere encabezado y separador")

    referencias = {"references/plantillas/instrucciones.md"}
    for fila in lineas[inicio + 2:fin]:
        if fila == marcador:
            continue
        plantilla = re.match(r"\|\s*`([^`]+)`\s*\|", fila)
        if plantilla is None:
            raise ValueError(f"{etiqueta}: fila de plantillas inválida: {fila}")
        referencias.add(f"references/plantillas/{plantilla[1]}")
    return referencias


def leer_texto(raiz, clave):
    try:
        texto = ruta_segura(raiz, f"metodo/{clave}").read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise ValueError(f"metodo/{clave}: {error}") from error
    if not texto.strip() or "\x00" in texto:
        raise ValueError(f"metodo/{clave}: se esperaba Markdown de texto no vacío")
    return texto.rstrip("\n") + "\n"


def huella(datos):
    return hashlib.sha256(datos).hexdigest()


def planificar(raiz):
    catalogo, textos = leer_metodo(raiz)
    artefactos = {}
    for cliente in CLIENTES:
        perfil = leer_json(ruta_segura(raiz, f"scripts/adaptadores/{cliente}.json"))
        salida = renderizar(catalogo, textos, cliente, perfil)
        artefactos.update({f"{cliente}/{ruta}": contenido.encode("utf-8") for ruta, contenido in salida.items()})
    return dict(sorted(artefactos.items()))


def preparar_escrituras(raiz, artefactos):
    ruta_inventario = ruta_segura(raiz, INVENTARIO)
    inventario = leer_json(ruta_inventario)
    for ruta, digest in inventario.items():
        if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise ValueError(f"{INVENTARIO}: huella inválida para {ruta}")

    cambios = {}
    conflictos = []
    for relativa, contenido in artefactos.items():
        ruta = ruta_segura(raiz, relativa)
        anterior = ruta.read_bytes() if ruta.exists() else None
        if anterior == contenido:
            continue
        if anterior is not None and inventario.get(relativa) != huella(anterior):
            conflictos.append(relativa)
        else:
            cambios[ruta] = contenido
    if conflictos:
        raise ValueError(
            "artefactos personalizados o sin registrar; se conservaron todas las salidas:\n  "
            + "\n  ".join(conflictos)
        )

    retirados = inventario.keys() - artefactos.keys()
    if retirados:
        raise ValueError(
            f"{INVENTARIO}: rutas retiradas; revisa sus archivos y quita del inventario las entradas retiradas:\n  "
            + "\n  ".join(sorted(retirados))
        )

    esperado = {ruta: huella(datos) for ruta, datos in artefactos.items()}
    contenido = (json.dumps(esperado, indent=2) + "\n").encode("utf-8")
    if ruta_inventario.read_bytes() != contenido:
        cambios[ruta_inventario] = contenido
    return cambios


def escribir(ruta, contenido):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = None
    try:
        with NamedTemporaryFile(dir=ruta.parent, prefix=".spicenode-", delete=False) as archivo:
            temporal = Path(archivo.name)
            archivo.write(contenido)
        temporal.replace(ruta)
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)


def main(argv=None, *, raiz=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="comprueba las salidas sin escribir")
    opciones = parser.parse_args(argv)
    raiz = (raiz or Path(__file__).parent.parent).resolve()
    try:
        artefactos = planificar(raiz)
        cambios = preparar_escrituras(raiz, artefactos)
        if opciones.check:
            if cambios:
                print("Artefactos sin actualizar:", file=sys.stderr)
                for ruta in cambios:
                    print(f"  {ruta.relative_to(raiz).as_posix()}", file=sys.stderr)
                return 1
        else:
            for ruta, contenido in cambios.items():
                escribir(ruta, contenido)
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    print(f"{len(artefactos)} artefactos comprobados" if opciones.check else
          f"{len(artefactos)} artefactos previstos, {len(cambios)} archivos actualizados")
    return 0


if __name__ == "__main__":
    sys.exit(main())
