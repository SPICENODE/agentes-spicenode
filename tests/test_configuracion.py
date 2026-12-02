import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import configuracion


REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts/configuracion.py"


def preferencias(**capas):
    return {"version": 1, "tipo": "preferencias", **capas}


def politica(**capas):
    return {"version": 1, "tipo": "politica", **capas}


class ConfiguracionTests(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.base = Path(temporal.name)
        self.proyecto = self.base / "aplicacion"
        self.proyecto.mkdir()
        self.almacen = self.base / "privado"
        self.almacen.mkdir()
        self.compartida = self.proyecto / ".spicenode.json"

    def ejecutar(self, operacion="resolver", *, proyecto=None, almacen=None,
                 cliente="codex", args=(), exito=True, env=None):
        comando = [sys.executable, "-B", "-X", "utf8", str(SCRIPT), operacion,
                   "--proyecto", str(proyecto or self.proyecto), "--directorio-privado", str(almacen or self.almacen)]
        if operacion == "resolver":
            comando += ["--cliente", cliente]
        respuesta = subprocess.run(comando + list(args), capture_output=True,
                                   encoding="utf-8", check=False, env=env)
        self.assertEqual(respuesta.returncode, 0 if exito else 2, respuesta.stderr or respuesta.stdout)
        if not exito:
            self.assertEqual(respuesta.stdout, "")
            return respuesta.stderr
        self.assertEqual(respuesta.stderr, "")
        return json.loads(respuesta.stdout) if operacion == "resolver" else Path(respuesta.stdout.strip())

    def escribir(self, ruta, dato):
        ruta.write_text(json.dumps(dato), encoding="utf-8")
        return ruta

    def test_precedencia_por_capa_y_cliente_con_procedencia_por_valor(self):
        modelo = {"proveedor": "ejemplo", "id": "modelo-proyecto",
                  "credencial": {"tipo": "env", "nombre": "TOKEN_FICTICIO"}}
        self.escribir(self.compartida, preferencias(
            comun={"idioma": "en", "detalle": "lite", "agentes": {"spice-revisor": {"activo": False, "modelo": modelo}}},
            clientes={"codex": {"detalle": "ultra"}, "claude": {"detalle": "off"}},
        ))
        privada = self.ejecutar("ruta-privada")
        self.escribir(privada, preferencias(
            comun={"detalle": "normal"},
            clientes={"codex": {"detalle": "off", "agentes": {"spice-revisor": {"activo": True}}}},
        ))
        sesion = self.escribir(self.base / "ejecucion.json", preferencias(
            comun={"idioma": "es-ES"},
            clientes={"codex": {
                "agentes": {"spice-revisor": {"modelo": {"proveedor": "ejemplo", "id": "modelo-sesion"}}},
                "flujos": {"sp-pr": False},
            }},
        ))

        salida = self.ejecutar(args=("--ejecucion", str(sesion)))
        datos, origen = salida["configuracion"], salida["procedencia"]
        self.assertEqual(datos["idioma"], "es-ES")
        self.assertEqual(origen["idioma"]["preferencia"], "ejecucion:$.comun.idioma")
        self.assertEqual(datos["detalle"], "off")
        self.assertEqual(origen["detalle"]["preferencia"], "usuario:$.clientes.codex.detalle")
        self.assertTrue(datos["agentes"]["spice-revisor"]["activo"])
        self.assertEqual(origen["agentes.spice-revisor.activo"]["preferencia"],
                         "usuario:$.clientes.codex.agentes.spice-revisor.activo")
        self.assertEqual(datos["agentes"]["spice-revisor"]["modelo"], {"proveedor": "ejemplo", "id": "modelo-sesion"})
        self.assertEqual(origen["agentes.spice-revisor.modelo.id"]["preferencia"],
                         "ejecucion:$.clientes.codex.agentes.spice-revisor.modelo.id")
        self.assertNotIn("agentes.spice-revisor.modelo", origen)
        self.assertNotIn("agentes.spice-revisor.modelo.credencial.nombre", origen)
        self.assertFalse(datos["flujos"]["sp-pr"])
        self.assertTrue(origen["flujos.sp-inicio"]["preferencia"].startswith("paquete:catalogo."))
        self.assertEqual(self.ejecutar(args=("--ejecucion", str(sesion))), salida)

        claude = self.ejecutar(cliente="claude")
        self.assertEqual(claude["configuracion"]["detalle"], "normal")
        self.assertEqual(claude["procedencia"]["detalle"]["preferencia"], "usuario:$.comun.detalle")
        self.assertEqual(claude["configuracion"]["agentes"]["spice-revisor"]["modelo"], modelo)
        self.assertEqual(claude["procedencia"]["agentes.spice-revisor.modelo.credencial.nombre"]["preferencia"],
                         "proyecto:$.comun.agentes.spice-revisor.modelo.credencial.nombre")

    def test_proyecto_usuario_y_ejecucion_no_relajan_host_y_admin(self):
        host = self.escribir(self.base / "host.json", politica(
            comun={"acciones": {"terminal": False}, "agentes_permitidos": ["spice", "spice-revisor"]},
            clientes={"codex": {"acciones": {"terminal": True}, "flujos_permitidos": ["sp-inicio", "sp-tarea"]}},
        ))
        admin = self.escribir(self.base / "admin.json", politica(
            comun={"acciones": {"terminal": True, "publicacion": False}, "agentes_permitidos": ["spice-revisor"]},
            clientes={"codex": {"flujos_permitidos": ["sp-tarea", "sp-registro"]}},
        ))
        relaja = preferencias(comun={"politicas": {"terminal": True, "publicacion": True}},
                              clientes={"codex": {"agentes": {"spice": {"activo": True}},
                                                 "flujos": {"sp-inicio": True}}})
        self.escribir(self.compartida, relaja)
        self.escribir(self.ejecutar("ruta-privada"), relaja)
        sesion = self.escribir(self.base / "sesion.json", relaja)
        salida = self.ejecutar(args=("--politica-host", str(host), "--politica-admin", str(admin),
                                    "--ejecucion", str(sesion)))

        ajustes, origen = salida["configuracion"], salida["procedencia"]
        self.assertFalse(ajustes["politicas"]["terminal"])
        self.assertFalse(ajustes["politicas"]["publicacion"])
        self.assertFalse(ajustes["agentes"]["spice"]["activo"])
        self.assertFalse(ajustes["flujos"]["sp-inicio"])
        self.assertEqual(origen["politicas.terminal"], {
            "preferencia": "ejecucion:$.comun.politicas.terminal",
            "restricciones": ["politica-host:$.comun.acciones.terminal"],
        })
        self.assertEqual(origen["agentes.spice.activo"], {
            "preferencia": "ejecucion:$.clientes.codex.agentes.spice.activo",
            "restricciones": ["politica-admin:$.comun.agentes_permitidos"],
        })
        self.assertEqual(origen["flujos.sp-inicio"]["restricciones"], ["politica-admin:$.clientes.codex.flujos_permitidos"])
        self.assertEqual(salida["restricciones"]["agentes_permitidos"], ["spice-revisor"])
        self.assertEqual(salida["restricciones"]["flujos_permitidos"], ["sp-tarea"])
        self.assertEqual(salida["restricciones"]["fuentes"], ["politica-host", "politica-admin"])

    def test_proveedor_prohibido_aborta_y_cliente_heredado_conserva_limites(self):
        host = self.escribir(self.base / "host.json", politica(comun={"proveedores_permitidos": []}))
        args = ("--politica-host", str(host))
        heredada = self.ejecutar(args=args)
        self.assertEqual(heredada["restricciones"]["proveedores_permitidos"], [])
        self.assertIsNone(heredada["configuracion"]["agentes"]["spice"]["modelo"])
        self.escribir(self.compartida, preferencias(comun={
            "agentes": {"spice": {"modelo": {"proveedor": "ficticio", "id": "modelo-ficticio"}}},
        }))
        fallo = self.ejecutar(args=args, exito=False)
        self.assertIn("proyecto:$.comun.agentes.spice.modelo.proveedor", fallo)
        self.assertIn("politica-host:$.comun.proveedores_permitidos", fallo)
        self.assertNotIn("ficticio", fallo)

    def test_preferencias_no_pueden_inyectar_la_politica_obligatoria(self):
        self.escribir(self.compartida, politica(comun={"acciones": {"terminal": True}}))
        self.assertIn("proyecto:$.tipo", self.ejecutar(exito=False))
        self.escribir(self.compartida, preferencias(comun={"politica-host": "/ruta/privada"}))
        self.assertIn("proyecto:$.comun.<clave-desconocida>", self.ejecutar(exito=False))
        archivo = self.escribir(self.proyecto / "host.json", politica())
        self.assertIn("politica-host:$", self.ejecutar(args=("--politica-host", str(archivo)), exito=False))

    def test_no_se_puede_borrar_un_limite_con_nulos_u_objetos_padre(self):
        host = self.escribir(self.base / "host.json", politica(comun={
            "acciones": {"terminal": False}, "agentes_permitidos": [], "flujos_permitidos": [],
        }))
        argumentos = ("--politica-host", str(host))
        privada = self.ejecutar("ruta-privada")
        ejecucion = self.base / "ejecucion.json"
        fuentes = (
            ("proyecto", self.compartida, argumentos),
            ("usuario", privada, argumentos),
            ("ejecucion", ejecucion, argumentos + ("--ejecucion", str(ejecucion))),
        )
        for fuente, archivo, args in fuentes:
            with self.subTest(fuente=fuente):
                for bloque, campo in (({"politicas": None}, "politicas"),
                                      ({"agentes": None}, "agentes"),
                                      ({"flujos": None}, "flujos")):
                    self.escribir(archivo, preferencias(clientes={"codex": bloque}))
                    fallo = self.ejecutar(args=args, exito=False)
                    self.assertIn(f"{fuente}:$.clientes.codex.{campo}: se esperaba un objeto", fallo)
                self.escribir(archivo, preferencias(clientes={"codex": {"politicas": {}, "agentes": {}, "flujos": {}}}))
                ajustes = self.ejecutar(args=args)["configuracion"]
                self.assertFalse(ajustes["politicas"]["terminal"])
                self.assertFalse(ajustes["agentes"]["spice"]["activo"])
                self.assertFalse(ajustes["flujos"]["sp-pr"])
                archivo.unlink()

    def test_rechaza_tipos_claves_y_json_no_estricto_sin_ecos(self):
        documentos = [
            ("null", "proyecto:$"),
            ('{"version": true, "tipo": "preferencias"}', "proyecto:$.version"),
            ('{"version": 1.0, "tipo": "preferencias"}', "proyecto:$.version"),
            ('{"version":1,"version":1,"tipo":"preferencias"}', "clave duplicada"),
            ('{"version":1,"tipo":"preferencias","comun":{"idioma":NaN}}', "número no finito"),
            ('{"version":1,"tipo":"preferencias","comun":{"idioma":1e999}}', "número no finito"),
            (json.dumps(preferencias(clientes={"claude": {"flujos": {"sp-pr": 1}}})), "$.clientes.claude.flujos.sp-pr"),
            (json.dumps(preferencias(clientes={"claude": {"agentes": {"NO-IMPRIMIR-ESTE-DATO": {}}}})),
             "$.clientes.claude.agentes.<clave-desconocida>"),
            (json.dumps(preferencias(comun={"agentes": {"spice": {"modelo": {
                "proveedor": "ejemplo", "id": "ejemplo", "credencial": "NO-IMPRIMIR-ESTE-DATO",
            }}}})), "$.comun.agentes.spice.modelo.credencial"),
        ]
        for documento, pista in documentos:
            with self.subTest(pista=pista):
                self.compartida.write_text(documento, encoding="utf-8")
                fallo = self.ejecutar(exito=False)
                self.assertIn(pista, fallo)
                self.assertNotIn("NO-IMPRIMIR-ESTE-DATO", fallo)

    def test_diagnosticos_json_indican_campo_sin_ecos(self):
        casos = [
            ('{"version":1,"tipo":"preferencias","comun":{"politicas":{"terminal":true,"terminal":false}}}',
             "$.comun.politicas.terminal", "clave duplicada"),
            ('{"version":1,"tipo":"preferencias","clientes":{"codex":{"politicas":{"terminal":NaN}}}}',
             "$.clientes.codex.politicas.terminal", "número no finito"),
            ('{"version":1,"tipo":"preferencias","comun":{"politicas":{"terminal":1e999}}}',
             "$.comun.politicas.terminal", "número no finito"),
            ('{"version":1,"tipo":"preferencias","comun":{"DATO-PRIVADO":"TOKEN-SECRETO","DATO-PRIVADO":false}}',
             "$.comun.<clave-desconocida>[1]", "clave duplicada"),
        ]
        for documento, ruta, problema in casos:
            with self.subTest(ruta=ruta, problema=problema):
                self.compartida.write_text(documento, encoding="utf-8")
                fallo = self.ejecutar(exito=False)
                self.assertIn(f"proyecto:{ruta}", fallo)
                self.assertIn(problema, fallo)
                self.assertNotIn("DATO-PRIVADO", fallo)
                self.assertNotIn("TOKEN-SECRETO", fallo)

    def test_politicas_host_y_admin_rechazan_enlaces_duros_desde_el_proyecto(self):
        for fuente in ("politica-host", "politica-admin"):
            with self.subTest(fuente=fuente):
                archivo = self.escribir(self.base / f"{fuente}.json", politica())
                os.link(archivo, self.proyecto / f"enlace-{fuente}.json")
                fallo = self.ejecutar(args=(f"--{fuente}", str(archivo)), exito=False)
                self.assertIn(f"{fuente}:$", fallo)
                self.assertIn("sin enlaces duros", fallo)

    def test_politica_rechaza_cambio_de_archivo_entre_comprobacion_y_apertura(self):
        archivo = self.escribir(self.base / "host.json", politica(comun={"acciones": {"terminal": False}}))
        sustituto = self.escribir(self.base / "sustituto.json", politica(comun={"acciones": {"terminal": True}}))
        abrir = os.open

        def sustituir(ruta, flags, *args, **kwargs):
            sustituto.replace(archivo)
            return abrir(ruta, flags, *args, **kwargs)

        with patch.object(configuracion.os, "open", side_effect=sustituir):
            with self.assertRaisesRegex(configuracion.ErrorConfiguracion, "archivo cambió antes de la lectura"):
                configuracion.politica_externa(archivo, self.proyecto, "politica-host")

    def test_version_incompatible_y_politica_invalida_fallan_sin_escribir(self):
        privado = self.ejecutar("ruta-privada")
        for version in (0, 2):
            with self.subTest(version=version):
                self.escribir(privado, {"version": version, "tipo": "preferencias"})
                antes = privado.read_bytes(), privado.stat().st_mtime_ns
                self.assertIn("usuario:$.version: versión incompatible", self.ejecutar(exito=False))
                self.assertEqual((privado.read_bytes(), privado.stat().st_mtime_ns), antes)
        self.escribir(privado, None)
        self.assertIn("usuario:$: se esperaba un objeto", self.ejecutar(exito=False))
        privado.unlink()
        host = self.escribir(self.base / "politica.json", politica(comun={"acciones": {"publicacion": 0}}))
        args = ("--politica-host", str(host))
        self.assertIn("politica-host:$.comun.acciones.publicacion", self.ejecutar(args=args, exito=False))
        self.escribir(host, {"version": 2, "tipo": "politica"})
        self.assertIn("politica-host:$.version", self.ejecutar(args=args, exito=False))
        host.unlink()
        self.assertIn("politica-host:$: falta el archivo indicado", self.ejecutar(args=args, exito=False))

    def test_aislamiento_canonico_de_proyectos(self):
        otro = self.base / "biblioteca"
        otro.mkdir()
        privada = self.ejecutar("ruta-privada")
        self.assertEqual(privada, self.ejecutar("ruta-privada", proyecto=otro / ".." / self.proyecto.name))
        self.assertNotEqual(privada, self.ejecutar("ruta-privada", proyecto=otro))
        self.escribir(privada, preferencias(comun={"idioma": "en"}))
        self.assertEqual(self.ejecutar()["configuracion"]["idioma"], "en")
        self.assertEqual(self.ejecutar(proyecto=otro)["configuracion"]["idioma"], "es")

    def test_almacen_privado_fuera_de_cualquier_repo_git(self):
        otro = self.base / "otro-repositorio"
        otro.mkdir()
        (otro / ".git").write_text("gitdir: metadata", encoding="utf-8")
        for almacen in (self.proyecto / ".privado", otro / "subdir" / "preferencias"):
            with self.subTest(almacen=almacen):
                fallo = self.ejecutar("ruta-privada", almacen=almacen, exito=False)
                self.assertIn("el almacén privado debe estar fuera", fallo)
                self.assertFalse(almacen.exists())

    def test_almacen_privado_no_sigue_enlaces_hacia_el_proyecto(self):
        dentro = self.proyecto / "preferencias"
        dentro.mkdir()
        alias = self.base / "alias"
        if sys.platform == "win32":
            comandos = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                        "New-Item -ItemType Junction -Path $env:SPICENODE_TEST_ALIAS "
                        "-Target $env:SPICENODE_TEST_TARGET -ErrorAction Stop | Out-Null"]
            entorno = {**os.environ, "SPICENODE_TEST_ALIAS": str(alias), "SPICENODE_TEST_TARGET": str(dentro)}
            try:
                resultado = subprocess.run(comandos, env=entorno, check=False, capture_output=True)
            except FileNotFoundError:
                self.skipTest("PowerShell no disponible para crear una unión de directorio")
            if resultado.returncode:
                self.skipTest("El entorno no permite crear una unión de directorio")
        else:
            alias.symlink_to(dentro, target_is_directory=True)
        self.assertIn("el almacén privado debe estar fuera",
                      self.ejecutar("ruta-privada", almacen=alias, exito=False))

    def test_archivo_privado_no_sigue_enlaces_simbolicos(self):
        archivo = self.escribir(self.proyecto / "perfil.json", preferencias(comun={"idioma": "en"}))
        privada = self.ejecutar("ruta-privada")
        try:
            privada.symlink_to(archivo)
        except OSError as fallo:
            self.skipTest(f"Enlaces simbólicos de archivo no disponibles ({fallo.errno})")
        self.assertIn("la ruta del archivo privado no puede ser un enlace", self.ejecutar(exito=False))
        self.assertIn("la ruta del archivo privado no puede ser un enlace",
                      self.ejecutar("ruta-privada", exito=False))

    def test_archivo_privado_no_admite_enlaces_duros(self):
        archivo = self.escribir(self.proyecto / "perfil.json", preferencias())
        privada = self.ejecutar("ruta-privada")
        os.link(archivo, privada)
        self.assertIn("archivo privado sin enlaces duros", self.ejecutar(exito=False))
        self.assertIn("archivo privado sin enlaces duros", self.ejecutar("ruta-privada", exito=False))

    def test_ruta_privada_existente_solo_recomienda_archivo_regular(self):
        privada = self.ejecutar("ruta-privada")
        self.escribir(privada, preferencias())
        self.assertEqual(self.ejecutar("ruta-privada"), privada)
        privada.unlink()
        privada.mkdir()
        self.assertIn("archivo regular", self.ejecutar("ruta-privada", exito=False))

    def test_ejemplos_publicados_se_validan_y_no_resuelven_credenciales(self):
        ejemplos = REPO / "config/ejemplos"
        self.compartida.write_bytes((ejemplos / "proyecto.json").read_bytes())
        self.ejecutar("ruta-privada").write_bytes((ejemplos / "usuario.json").read_bytes())
        entorno = {**os.environ, "SPICENODE_TOKEN_EJEMPLO": "valor-secreto-de-prueba"}
        datos = self.ejecutar(args=("--politica-host", str(ejemplos / "politica.json")), env=entorno)
        self.assertNotIn("valor-secreto-de-prueba", json.dumps(datos))
        self.assertFalse(datos["configuracion"]["agentes"]["spice-explorador"]["activo"])
        self.assertFalse(datos["configuracion"]["politicas"]["terminal"])
        self.assertEqual(datos["configuracion"]["agentes"]["spice-revisor"]["modelo"]["credencial"],
                         {"tipo": "env", "nombre": "SPICENODE_TOKEN_EJEMPLO"})


if __name__ == "__main__":
    unittest.main()
