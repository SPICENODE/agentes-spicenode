"""Genera los artefactos versionados del método. Usa --check para solo comprobar."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile

# Importar el adaptador no debe crear __pycache__ durante --check.
sys.dont_write_bytecode = True
from adaptadores import CLIENTES, renderizar
from fuente_metodo import leer_json, leer_metodo, ruta_segura


INVENTARIO = "scripts/artefactos-generados.json"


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
