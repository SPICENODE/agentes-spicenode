import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest


REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts/configuracion.py"
BASE = {"proveedor": "enlace-demo", "id": "modelo-nube"}
LOCAL = {"proveedor": "equipo-demo", "id": "modelo-local:8b"}


def ficha(seleccion=BASE, **ajustes):
    return {**seleccion, "disponible": True, "estado_credencial": "no_requerida", **ajustes}


def agente_propio(modelo):
    return {"modelo": modelo, "perfil": {
        "descripcion": "Analiza resultados de prueba", "instrucciones": "Revisa con evidencia.",
    }}


def escalar_yaml(artefacto, clave):
    frontmatter = artefacto.split("---\n", 2)[1]
    valor = next(linea.split(": ", 1)[1] for linea in frontmatter.splitlines() if linea.startswith(f"{clave}: "))
    return json.loads(valor) if valor.startswith('"') else valor


class ModelosTests(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.base = Path(temporal.name)
        self.proyecto = self.base / "proyecto"
        self.proyecto.mkdir()
        self.inventario = self.base / "inventario.json"
        self.observacion = self.base / "observacion.json"
        self.politica = self.base / "politica.json"
        self.ref = {"tipo": "env", "nombre": "SPICENODE_MODELO_PRUEBA"}

    def guardar(self, ruta, dato):
        ruta.write_text(json.dumps(dato), encoding="utf-8")

    def preferencias(self, **campos):
        self.guardar(self.proyecto / ".spicenode.json", {"version": 1, "tipo": "preferencias", "comun": campos})

    def catalogo(self, cliente, fichas, **extras):
        self.guardar(self.inventario, {"version": 1, "cliente": cliente, "heredado": BASE, "modelos": fichas, **extras})
        return ("--inventario-modelos", str(self.inventario))

    def ejecutar(self, cliente="codex", args=(), *, exito=True):
        proceso = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(SCRIPT), "plan-agentes",
             "--proyecto", str(self.proyecto), "--directorio-privado", str(self.base / "privado"),
             "--cliente", cliente, *args],
            capture_output=True, encoding="utf-8", check=False,
            env={**os.environ, "SPICENODE_MODELO_PRUEBA": "VALOR-SECRETO-NO-LEER-PRUEBA"},
        )
        self.assertEqual(proceso.returncode, 0 if exito else 2, proceso.stderr)
        self.assertNotIn("VALOR-SECRETO-NO-LEER-PRUEBA", proceso.stdout + proceso.stderr)
        if not exito:
            self.assertEqual(proceso.stdout, "")
            return proceso.stderr
        self.assertEqual(proceso.stderr, "")
        return json.loads(proceso.stdout)

    def test_hereda_sin_inventario_y_opciones_heredadas_no_fijan_modelo(self):
        base = self.ejecutar()
        informe = base["modelos"]["spice-revisor"]
        self.assertIsNone(informe["solicitado"])
        self.assertIsNone(informe["efectivo"])
        self.assertEqual(informe["estado_efectivo"], "no_verificado")
        self.assertEqual(informe["emitido"], {})
        self.preferencias(agentes={"spice-revisor": {"modelo": {"opciones": {"esfuerzo": "low"}}}})
        for cliente, campo in (("codex", "model_reasoning_effort"), ("claude", "effort")):
            with self.subTest(cliente=cliente):
                args = self.catalogo(cliente, [ficha(opciones={"esfuerzo": ["low"]})])
                plan = self.ejecutar(cliente, args)
                informe = plan["modelos"]["spice-revisor"]
                self.assertEqual(informe["emitido"], {campo: "low"})
                self.assertEqual(informe["heredado_declarado"], BASE)
                self.assertEqual(informe["estado_efectivo"], "no_verificado")
                if cliente == "codex":
                    documento = tomllib.loads(plan["archivos"]["agents/spice-revisor.toml"]["contenido"])
                    self.assertNotIn("model", documento)
                    self.assertEqual(documento[campo], "low")
                else:
                    documento = plan["archivos"]["agents/spice-revisor.md"]["contenido"]
                    self.assertEqual(escalar_yaml(documento, campo), "low")
                    self.assertEqual(escalar_yaml(documento, "model"), "inherit")

    def test_opencode_compila_dos_proveedores_incluido_local_sin_tocar_credenciales(self):
        self.preferencias(agentes={
            "spice-revisor": {"modelo": {**BASE, "credencial": self.ref}},
            "analista-demo": agente_propio({**LOCAL, "opciones": {"variante": "profunda"}}),
        })
        args = self.catalogo("opencode", [
            ficha(credencial=self.ref, estado_credencial="disponible"),
            ficha(LOCAL, origen="local", opciones={"variante": ["profunda"]}),
        ])
        plan = self.ejecutar("opencode", args)
        paquetes = plan["archivos"]["agents/spice-revisor.md"]["contenido"]
        propio = plan["archivos"]["agents/analista-demo.md"]["contenido"]
        self.assertEqual(escalar_yaml(paquetes, "model"), "enlace-demo/modelo-nube")
        self.assertEqual(escalar_yaml(propio, "model"), "equipo-demo/modelo-local:8b#profunda")
        self.assertNotIn(self.ref["nombre"], paquetes)
        self.assertEqual(plan["modelos"]["analista-demo"]["origen_declarado"], "local")
        self.assertIsNone(plan["modelos"]["analista-demo"]["efectivo"])

    def test_codex_y_claude_emiten_campos_compatibles_con_proveedor_heredado(self):
        configurado = {**BASE, "id": "modelo-configurado"}
        for cliente in ("codex", "claude"):
            with self.subTest(cliente=cliente):
                opciones = {"esfuerzo": "high"}
                capacidades = {"esfuerzo": ["high"]}
                if cliente == "codex":
                    opciones["verbosidad"] = "medium"
                    capacidades["verbosidad"] = ["medium"]
                self.preferencias(agentes={
                    "spice-revisor": {"modelo": {**configurado, "opciones": opciones}},
                    "analista-demo": agente_propio(configurado),
                })
                args = self.catalogo(cliente, [ficha(), ficha(configurado, opciones=capacidades), ficha(LOCAL)])
                plan = self.ejecutar(cliente, args)
                for nombre in ("analista-demo", "spice-revisor"):
                    if cliente == "codex":
                        datos = tomllib.loads(plan["archivos"][f"agents/{nombre}.toml"]["contenido"])
                        self.assertEqual(datos["model"], configurado["id"])
                        self.assertNotIn("model_provider", datos)
                        if nombre == "spice-revisor":
                            self.assertEqual(datos["model_reasoning_effort"], "high")
                            self.assertEqual(datos["model_verbosity"], "medium")
                    else:
                        datos = plan["archivos"][f"agents/{nombre}.md"]["contenido"]
                        self.assertEqual(escalar_yaml(datos, "model"), configurado["id"])
                        if nombre == "spice-revisor":
                            self.assertEqual(escalar_yaml(datos, "effort"), "high")
                self.preferencias(agentes={"spice-revisor": {"modelo": LOCAL}})
                self.assertIn("este cliente usa el proveedor de la sesión", self.ejecutar(cliente, args, exito=False))

    def test_opciones_incompatibles_no_se_ignoran(self):
        for cliente, opciones, pista in (
            ("codex", {"variante": "rapida"}, "opciones.variante: opción sin campo nativo"),
            ("codex", {"esfuerzo": "high"}, "opciones.esfuerzo: el modelo del inventario no declara"),
            ("claude", {"verbosidad": "high"}, "opciones.verbosidad: opción sin campo nativo"),
            ("claude", {"esfuerzo": "ultra"}, "nivel de esfuerzo no admitido"),
            ("opencode", {"variante": "otra"}, "opciones.variante: el modelo del inventario no declara"),
        ):
            with self.subTest(cliente=cliente, opciones=opciones):
                self.preferencias(agentes={"spice-revisor": {"modelo": {**BASE, "opciones": opciones}}})
                args = self.catalogo(cliente, [ficha(opciones={"esfuerzo": ["low", "ultra"], "variante": ["rapida"]})])
                self.assertIn(pista, self.ejecutar(cliente, args, exito=False))

    def test_modelo_acceso_y_credencial_ausentes_son_errores_accionables(self):
        solicitud = {**BASE, "id": "modelo-solicitado"}
        self.preferencias(agentes={"spice-revisor": {"modelo": solicitud}})
        self.assertIn("--inventario-modelos", self.ejecutar(exito=False))
        self.assertIn("no figura en el inventario",
                      self.ejecutar(args=self.catalogo("codex", []), exito=False))
        for fichas, pista in (
            ([ficha()], "no figura en el inventario"),
            ([ficha(), ficha(solicitud, disponible=False)], "falta de acceso"),
            ([ficha(), ficha(solicitud, estado_credencial="ausente")], "configura una credencial"),
        ):
            with self.subTest(pista=pista):
                self.assertIn(pista, self.ejecutar(args=self.catalogo("codex", fichas), exito=False))
        self.preferencias(agentes={"spice-revisor": {"modelo": {**solicitud, "credencial": self.ref}}})
        args = self.catalogo("codex", [ficha(), ficha(solicitud, estado_credencial="disponible")])
        self.assertIn("referencia no coincide", self.ejecutar(args=args, exito=False))

    def test_alternativa_requiere_autorizacion_exacta_y_no_reemplaza_el_modelo(self):
        alterna = {**LOCAL, "condiciones": ["limite", "error_transitorio"], "max_intentos": 1}
        self.preferencias(agentes={"spice-revisor": {"modelo": {**BASE, "alternativa": alterna}}})
        args = self.catalogo("opencode", [ficha(), ficha(LOCAL)])
        self.assertIn("requiere --autorizar-alternativa", self.ejecutar("opencode", args, exito=False))
        incorrecta = ("--autorizar-alternativa", "spice-revisor=equipo-demo/modelo-local:8b@limite")
        self.assertIn("requiere --autorizar-alternativa", self.ejecutar("opencode", args + incorrecta, exito=False))
        correcta = ("--autorizar-alternativa", "spice-revisor=equipo-demo/modelo-local:8b@error_transitorio,limite")
        plan = self.ejecutar("opencode", args + correcta)
        informe = plan["modelos"]["spice-revisor"]
        self.assertFalse(informe["alternativa"]["ejecutada"])
        self.assertEqual({clave: informe["alternativa"][clave] for clave in alterna}, alterna)
        self.assertEqual(informe["alternativa"]["emitible"], {"model": "equipo-demo/modelo-local:8b"})
        self.assertEqual(escalar_yaml(plan["archivos"]["agents/spice-revisor.md"]["contenido"], "model"),
                         "enlace-demo/modelo-nube")
        no_disponible = self.catalogo("opencode", [ficha(disponible=False), ficha(LOCAL)])
        self.assertIn("falta de acceso", self.ejecutar("opencode", no_disponible + correcta, exito=False))
        self.guardar(self.politica, {"version": 1, "tipo": "politica", "comun": {"proveedores_permitidos": ["enlace-demo"]}})
        fallo = self.ejecutar("opencode", args + correcta + ("--politica-host", str(self.politica)), exito=False)
        self.assertIn("modelo.alternativa.proveedor", fallo)

    def test_herencia_anidada_valida_todos_los_modelos_posibles_del_invocador(self):
        segundo = {**BASE, "id": "modelo-padre-dos"}
        tercero = {**BASE, "id": "modelo-padre-tres"}
        hijo = agente_propio({"opciones": {"esfuerzo": "high"}})
        self.preferencias(agentes={"hijo-demo": hijo})
        fichas = [ficha(opciones={"esfuerzo": ["high"]}),
                  ficha(segundo, opciones={"esfuerzo": ["low"]}),
                  ficha(tercero, opciones={"esfuerzo": ["high"]})]

        def padre(modelo):
            agente = agente_propio(modelo)
            agente["perfil"].update(capacidades=["delegacion"], delega=["hijo-demo"])
            return agente

        for cliente in ("claude", "codex"):
            with self.subTest(cliente=cliente):
                args = self.catalogo(cliente, fichas)
                directo = self.ejecutar(cliente, args)
                self.assertEqual(directo["modelos"]["hijo-demo"]["heredado_declarado"], BASE)
                self.preferencias(agentes={
                    "hijo-demo": hijo, "padre-dos": padre(segundo), "padre-tres": padre(tercero),
                })
                fallo = self.ejecutar(cliente, args, exito=False)
                self.assertIn("hijo-demo.modelo.opciones.esfuerzo", fallo)
                self.assertIn("no declara esta opción", fallo)

                compatibles = [ficha(modelo, opciones={"esfuerzo": ["high"]}) for modelo in (BASE, segundo, tercero)]
                args = self.catalogo(cliente, compatibles)
                self.guardar(self.observacion, {
                    "version": 1, "cliente": cliente, "ejecucion": "turno-anidado",
                    "agentes": {"hijo-demo": {**segundo, "opciones": {"esfuerzo": "high"}}},
                })
                plan = self.ejecutar(cliente, (*args, "--observacion-modelos", str(self.observacion)))
                resultado = plan["modelos"]["hijo-demo"]
                self.assertEqual(resultado["modelos_heredados_declarados"], [BASE, segundo, tercero])
                self.assertIsNone(resultado["heredado_declarado"])
                self.assertEqual(resultado["efectivo"]["id"], segundo["id"])
                self.assertIsNone(resultado["coincide_con_el_plan"])
                self.assertIn("high", resultado["emitido"].values())
                self.preferencias(agentes={"hijo-demo": hijo})

    def test_opencode_reporta_modelo_del_padre_observado_sin_elegirlo_por_el_hijo(self):
        padre = agente_propio(LOCAL)
        padre["perfil"].update(capacidades=["delegacion"], delega=["hijo-demo"])
        self.preferencias(agentes={"padre-demo": padre, "hijo-demo": agente_propio(None)})
        args = self.catalogo("opencode", [ficha(), ficha(LOCAL, origen="local")])
        self.guardar(self.observacion, {
            "version": 1, "cliente": "opencode", "ejecucion": "turno-anidado",
            "agentes": {"hijo-demo": LOCAL},
        })
        plan = self.ejecutar("opencode", (*args, "--observacion-modelos", str(self.observacion)))
        hijo = plan["modelos"]["hijo-demo"]
        self.assertEqual(hijo["modelos_heredados_declarados"], [BASE, LOCAL])
        self.assertEqual(hijo["efectivo"], LOCAL)
        self.assertIsNone(hijo["coincide_con_el_plan"])
        self.assertNotIn("\nmodel:", plan["archivos"]["agents/hijo-demo.md"]["contenido"])

    def test_modelo_de_claude_se_serializa_como_texto_yaml_en_paquete_y_perfil_propio(self):
        seleccion = {**BASE, "id": "0x10"}
        self.preferencias(agentes={"spice-revisor": {"modelo": seleccion}, "analista-demo": agente_propio(seleccion)})
        plan = self.ejecutar("claude", self.catalogo("claude", [ficha(), ficha(seleccion)]))
        for nombre in ("analista-demo", "spice-revisor"):
            with self.subTest(nombre=nombre):
                frontmatter = plan["archivos"][f"agents/{nombre}.md"]["contenido"].split("---\n", 2)[1]
                escalar = next(linea.removeprefix("model: ") for linea in frontmatter.splitlines()
                               if linea.startswith("model: "))
                self.assertEqual(escalar, '"0x10"')
                self.assertEqual(json.loads(escalar), seleccion["id"])

    def test_politica_de_proveedores_se_aplica_al_modelo_heredado(self):
        self.guardar(self.politica, {"version": 1, "tipo": "politica", "comun": {"proveedores_permitidos": ["equipo-demo"]}})
        politicas = ("--politica-host", str(self.politica))
        self.assertIn("falta declarar el modelo heredado", self.ejecutar(args=politicas, exito=False))
        args = self.catalogo("codex", [ficha(), ficha(LOCAL)])
        self.assertIn("proveedor está excluido", self.ejecutar(args=args + politicas, exito=False))

    def test_roles_en_linea_y_referencias_preservan_su_modelo(self):
        ruta = self.base / "agentes.json"
        self.guardar(ruta, {"version": 1, "cliente": "codex", "agentes": ["revisor-existente"]})
        args = ("--inventario-host", str(ruta))
        for solicitud in (BASE, {"opciones": {"esfuerzo": "high"}}):
            self.preferencias(agentes={"spice": {"modelo": solicitud}})
            for cliente in ("codex", "claude"):
                with self.subTest(cliente=cliente, solicitud=solicitud):
                    self.assertIn("rol en línea del cliente", self.ejecutar(cliente, exito=False))
            self.preferencias(agentes={
                "analista-demo": {"perfil": {"referencia": "revisor-existente"}, "modelo": solicitud},
            })
            self.assertIn("perfil existente referenciado", self.ejecutar(args=args, exito=False))
        self.preferencias(agentes={"analista-demo": {"perfil": {"referencia": "revisor-existente"}}})
        self.guardar(self.politica, {"version": 1, "tipo": "politica", "comun": {"proveedores_permitidos": ["enlace-demo"]}})
        args += ("--politica-host", str(self.politica))
        modelos = self.catalogo("codex", [ficha()])
        self.assertIn("modelo heredado o del perfil existente", self.ejecutar(args=args + modelos, exito=False))
        modelos = self.catalogo("codex", [ficha()], referencias={"revisor-existente": BASE})
        plan = self.ejecutar(args=args + modelos)
        self.assertEqual(plan["modelos"]["analista-demo"]["emitido"], {})
        self.assertNotIn("agents/revisor-existente.toml", plan["archivos"])

        modelos = self.catalogo("codex", [ficha(), ficha(LOCAL)], referencias={"revisor-existente": LOCAL})
        self.assertIn("el perfil referenciado no usa el proveedor de la sesión",
                      self.ejecutar(args=("--inventario-host", str(ruta), *modelos), exito=False))

    def test_observacion_se_reporta_aparte_y_no_cambia_el_artefacto(self):
        self.preferencias(agentes={"spice-revisor": {"modelo": BASE}})
        args = self.catalogo("codex", [ficha()])
        observado = {**BASE, "id": "modelo-observado"}
        self.guardar(self.observacion, {
            "version": 1, "cliente": "codex", "ejecucion": "turno-prueba",
            "agentes": {"spice-revisor": observado},
        })
        plan = self.ejecutar(args=args + ("--observacion-modelos", str(self.observacion)))
        informe = plan["modelos"]["spice-revisor"]
        self.assertEqual(informe["efectivo"], observado)
        self.assertEqual(informe["estado_efectivo"], "observacion_aportada")
        self.assertEqual(informe["ejecucion_observada"], "turno-prueba")
        self.assertEqual(informe["ejecucion_observada"], "turno-prueba")
        self.assertEqual(informe["estado_efectivo"], "observacion_aportada")
        self.assertFalse(informe["coincide_con_el_plan"])
        self.assertEqual(tomllib.loads(plan["archivos"]["agents/spice-revisor.toml"]["contenido"])["model"], BASE["id"])

        self.guardar(self.politica, {
            "version": 1, "tipo": "politica", "comun": {"proveedores_permitidos": ["enlace-demo"]},
        })
        self.guardar(self.observacion, {
            "version": 1, "cliente": "codex", "ejecucion": "turno-externo",
            "agentes": {"spice-revisor": LOCAL},
        })
        fallo = self.ejecutar(args=args + ("--observacion-modelos", str(self.observacion),
                                           "--politica-host", str(self.politica)), exito=False)
        self.assertIn("observacion-modelos:$.agentes.spice-revisor.proveedor", fallo)
        self.assertIn("excluido por la política", fallo)


if __name__ == "__main__":
    unittest.main()
