import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest


REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts/configuracion.py"
CLIENTES = ("opencode", "claude", "codex")


def perfil(nombre=None, **campos):
    datos = {"descripcion": "Analiza resultados", "instrucciones": "Revisa con evidencia verificable.", **campos}
    if nombre is not None:
        datos["nombre"] = nombre
    return {"perfil": datos}


class PerfilesTests(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.base = Path(temporal.name)
        self.proyecto = self.base / "aplicacion"
        self.proyecto.mkdir()
        self.privado = self.base / "privado"
        self.preferencias = self.proyecto / ".spicenode.json"

    def ejecutar(self, operacion="plan-agentes", *, cliente="codex", args=(), exito=True, script=SCRIPT):
        comando = [sys.executable, "-B", "-X", "utf8", str(script), operacion,
                   "--proyecto", str(self.proyecto), "--directorio-privado", str(self.privado)]
        if operacion != "ruta-privada":
            comando += ["--cliente", cliente]
        respuesta = subprocess.run(comando + list(args), capture_output=True, encoding="utf-8", check=False)
        self.assertEqual(respuesta.returncode, 0 if exito else 2, respuesta.stderr or respuesta.stdout[:600])
        if not exito:
            self.assertEqual(respuesta.stdout, "")
            return respuesta.stderr
        self.assertEqual(respuesta.stderr, "")
        return json.loads(respuesta.stdout) if operacion != "ruta-privada" else Path(respuesta.stdout.strip())

    def escribir(self, ruta, dato):
        ruta.write_text(json.dumps(dato), encoding="utf-8")
        return ruta

    def preferencias_comunes(self, **campos):
        self.escribir(self.preferencias, {"version": 1, "tipo": "preferencias", "comun": campos})

    def test_plan_por_defecto_coincide_con_los_artefactos_del_paquete(self):
        for cliente in CLIENTES:
            with self.subTest(cliente=cliente):
                plan = self.ejecutar(cliente=cliente)
                self.assertEqual(plan["asignaciones"]["spice-revisor"], "spice-revisor")
                self.assertEqual(len(plan["flujos"]), 9)
                for ruta, archivo in plan["archivos"].items():
                    original = (REPO / cliente / ruta).read_bytes()
                    self.assertEqual(archivo["contenido"].encode("utf-8"), original)
                    self.assertEqual(archivo["sha256"], hashlib.sha256(original).hexdigest())
        self.assertFalse(self.privado.exists())

    def test_renombra_agente_y_recompila_flujo_e_instrucciones_en_los_tres_clientes(self):
        for nombre in ("analista-demo-nuevo", "Analista_Demo"):
            self.preferencias_comunes(
                agentes={
                    "analista-demo": perfil(nombre, alcance=["src/**"]),
                    "spice-revisor": {"activo": False},
                },
                roles={"spice-revisor": "analista-demo"},
            )
            for cliente in CLIENTES:
                with self.subTest(nombre=nombre, cliente=cliente):
                    plan = self.ejecutar(cliente=cliente)
                    self.assertEqual(plan["asignaciones"]["spice-revisor"], nombre)
                    self.assertEqual(plan["flujos"]["sp-revisar"], {
                        "rol": "spice-revisor", "agente": nombre, "modo": "delegado",
                    })
                    sus = ".toml" if cliente == "codex" else ".md"
                    archivo = plan["archivos"][f"agents/{nombre}{sus}"]["contenido"]
                    self.assertIn("src/**", archivo)
                    if cliente == "codex":
                        datos = tomllib.loads(archivo)
                        self.assertEqual(datos["name"], nombre)
                        self.assertFalse(datos["features"]["shell_tool"])
                    elif cliente == "claude":
                        self.assertIn("tools: Read, Grep, Glob\n", archivo)
                    else:
                        self.assertIn('action: shell\n    resource: "*"\n    effect: deny', archivo)
                    prefijo = "skills" if cliente == "codex" else "commands"
                    url = f"{prefijo}/sp-revisar" + ("/SKILL.md" if cliente == "codex" else ".md")
                    comando = plan["archivos"][url]["contenido"]
                    self.assertIn(nombre, comando)
                    self.assertNotIn("spice-revisor", comando)
                    self.assertNotIn(f"agents/spice-revisor{sus}", plan["archivos"])

    def test_roles_y_agentes_opcionales_y_flujo_requerido_desactivado(self):
        base = self.ejecutar()
        agentes = dict.fromkeys(base["configuracion"]["agentes"], {"activo": False})
        roles = {**dict.fromkeys(base["asignaciones"]), "spice-revisor": "analista-demo"}
        agentes["analista-demo"] = perfil()
        flujos = {**dict.fromkeys(base["flujos"], False), "sp-revisar": True}
        self.preferencias_comunes(agentes=agentes, roles=roles, flujos=flujos)
        plan = self.ejecutar()
        self.assertEqual(set(plan["flujos"]), {"sp-revisar"})
        self.assertEqual([ruta for ruta in plan["archivos"] if ruta.startswith("agents/")],
                         ["agents/analista-demo.toml"])
        self.assertNotIn("skills/sp-inicio/SKILL.md", plan["archivos"])

        agentes["analista-demo"]["activo"] = False
        self.preferencias_comunes(agentes=agentes, roles=roles, flujos=flujos)
        fallo = self.ejecutar(exito=False)
        self.assertIn("flujos.sp-revisar", fallo)
        self.assertIn("rol requerido spice-revisor no tiene un agente activo", fallo)
        self.assertFalse(self.ejecutar("resolver")["configuracion"]["agentes"]["analista-demo"]["activo"])

    def test_referencia_host_por_nombre_sin_copiar_archivos(self):
        self.preferencias_comunes(
            agentes={"revision-previa": {"perfil": {"referencia": "lector-previo"}}},
            roles={"spice-revisor": "revision-previa"},
        )
        self.assertIn("nombre exacto no figura", self.ejecutar(exito=False))
        inventario = self.escribir(self.base / "inventario.json", {
            "version": 1, "cliente": "codex", "agentes": ["lector-previo"],
        })
        antes = inventario.read_bytes(), inventario.stat().st_mtime_ns
        plan = self.ejecutar(args=("--inventario-host", str(inventario)))
        self.assertEqual(plan["referencias_host"], {"revision-previa": "lector-previo"})
        self.assertEqual(plan["verificacion_referencias"], "inventario_declarado")
        self.assertNotIn("agents/lector-previo.toml", plan["archivos"])
        self.assertIn("lector-previo", plan["archivos"]["skills/sp-revisar/SKILL.md"]["contenido"])
        self.assertEqual((inventario.read_bytes(), inventario.stat().st_mtime_ns), antes)
        self.assertIn("corresponde a otro cliente",
                      self.ejecutar(cliente="claude", args=("--inventario-host", str(inventario)), exito=False))

    def test_colisiones_casefold_con_el_plan_con_el_paquete_y_con_inventario(self):
        self.preferencias_comunes(agentes={"primero-demo": perfil("Nombre"), "segundo-demo": perfil("nombre")})
        self.assertIn("nombre nativo en conflicto", self.ejecutar(exito=False))
        self.preferencias_comunes(agentes={"primero-demo": perfil("SPICE-REVISOR")})
        self.assertIn("otro agente o con el paquete", self.ejecutar(exito=False))
        self.preferencias_comunes(agentes={"primero-demo": perfil("Nombre")})
        inventario = self.escribir(self.base / "inventario.json", {
            "version": 1, "cliente": "codex", "agentes": ["nombre"],
        })
        self.assertIn("en conflicto con un agente del cliente",
                      self.ejecutar(args=("--inventario-host", str(inventario)), exito=False))

    def test_destinos_inexistentes_ciclos_y_delegacion_con_nombres_resueltos(self):
        reglas = {"capacidades": ["lectura", "delegacion"], "delega": ["segundo-demo"]}
        self.preferencias_comunes(agentes={"primero-demo": perfil(**reglas)})
        self.assertIn("agente de destino inexistente", self.ejecutar(exito=False))
        self.preferencias_comunes(roles={"spice-revisor": "ausente-demo"})
        self.assertIn("agente asignado inexistente", self.ejecutar(exito=False))
        self.preferencias_comunes(agentes={
            "primero-demo": perfil(**reglas),
            "segundo-demo": perfil(capacidades=["delegacion"], delega=["primero-demo"]),
        })
        self.assertIn("ciclo de delegación", self.ejecutar(exito=False))
        self.preferencias_comunes(
            agentes={"primero-demo": perfil(capacidades=["delegacion"], delega=["spice-entrevistador"])},
            roles={"spice": "spice-entrevistador", "spice-revisor": "primero-demo"},
        )
        self.assertIn("ciclo de delegación", self.ejecutar(cliente="opencode", exito=False))
        self.preferencias_comunes(agentes={
            "primero-demo": perfil(**reglas),
            "segundo-demo": perfil("agente-destino"),
        })
        plan = self.ejecutar(cliente="opencode")
        instrucciones = plan["archivos"]["agents/primero-demo.md"]["contenido"]
        self.assertIn("Delega solo en estos agentes del plan: `agente-destino`.", instrucciones)
        self.assertNotIn("segundo-demo", instrucciones)

    def test_perfiles_por_cliente_y_capacidad_que_el_adaptador_no_admite(self):
        self.escribir(self.preferencias, {
            "version": 1, "tipo": "preferencias",
            "clientes": {
                "opencode": {"agentes": {"analista-demo": perfil(capacidades=["web"])}},
                "codex": {"agentes": {"analista-demo": perfil(capacidades=["web"])}},
            },
        })
        self.assertIn("agents/analista-demo.md", self.ejecutar(cliente="opencode")["archivos"])
        self.assertNotIn("agents/analista-demo.md", self.ejecutar(cliente="claude")["archivos"])
        self.assertIn("capacidad no admitida por codex", self.ejecutar(exito=False))
        self.preferencias_comunes(agentes={"analista-demo": perfil(alcance=["src/../privado"])})
        self.assertIn("patrón relativo", self.ejecutar(exito=False))

    def test_politica_se_aplica_al_id_neutral_al_nombre_nativo_y_a_capacidades(self):
        self.preferencias_comunes(agentes={"analista-demo": perfil("analista-nativo", capacidades=["terminal"])})
        politicas = self.base / "politicas.json"
        args = ("--politica-host", str(politicas))
        self.escribir(politicas, {"version": 1, "tipo": "politica", "comun": {
            "acciones": {"terminal": False},
            "agentes_permitidos": ["analista-demo"],
        }})
        resuelto = self.ejecutar("resolver", args=args)
        self.assertFalse(resuelto["configuracion"]["agentes"]["analista-demo"]["activo"])
        self.assertEqual(resuelto["procedencia"]["agentes.analista-demo.activo"]["restricciones"],
                         ["politica-host:$.comun.agentes_permitidos"])

        self.escribir(politicas, {"version": 1, "tipo": "politica", "comun": {"acciones": {"terminal": False}}})
        self.assertIn("capacidad excluida por la configuración efectiva", self.ejecutar(args=args, exito=False))
        self.preferencias_comunes(agentes={"analista-demo": perfil("analista-nativo")})
        plan = self.ejecutar(cliente="claude", args=args)
        comando = plan["archivos"]["commands/sp-revisar.md"]["contenido"]
        self.assertNotIn("!`git", comando)
        self.assertIn("terminal está desactivado", comando)
        self.assertNotIn("allowed-tools", comando)
        self.assertIn("disallowedTools: Bash", plan["archivos"]["agents/spice-revisor.md"]["contenido"])
        plan_codex = self.ejecutar(args=args)
        revisor = tomllib.loads(plan_codex["archivos"]["agents/spice-revisor.toml"]["contenido"])
        self.assertFalse(revisor["features"]["shell_tool"])

    def test_agentes_en_linea_no_pueden_usarse_como_subagentes_nativos(self):
        for cliente in ("claude", "codex"):
            with self.subTest(cliente=cliente):
                self.preferencias_comunes(roles={"spice-revisor": "spice-entrevistador"})
                fallo = self.ejecutar(cliente=cliente, exito=False)
                self.assertIn("flujos.sp-revisar", fallo)
                self.assertIn("perfil invocable", fallo)
                self.preferencias_comunes(agentes={
                    "analista-demo": perfil(capacidades=["delegacion"], delega=["spice-entrevistador"]),
                })
                self.assertIn("perfil invocable", self.ejecutar(cliente=cliente, exito=False))

    def test_opencode_ejecuta_flujo_principal_renombrado_sin_delegar(self):
        base = self.ejecutar(cliente="opencode")
        flujos = {**dict.fromkeys(base["flujos"], False), "sp-breve": True}
        self.preferencias_comunes(
            flujos=flujos, agentes={"principal-demo": perfil("redactor-demo")},
            roles={"spice": "principal-demo"}, politicas={"delegacion": False},
        )
        plan = self.ejecutar(cliente="opencode")
        self.assertEqual(plan["flujos"]["sp-breve"]["modo"], "directo")
        self.assertIn("agent: redactor-demo\nsubagent: false\n", plan["archivos"]["commands/sp-breve.md"]["contenido"])
        for cliente in ("claude", "codex"):
            self.assertIn("el flujo requiere delegación", self.ejecutar(cliente=cliente, exito=False))

    def test_ciclos_de_delegacion_desde_actor_real_del_flujo(self):
        self.preferencias_comunes(roles={"spice": "spice-revisor"})
        self.assertIn("ciclo de delegación", self.ejecutar(cliente="opencode", exito=False))
        self.preferencias_comunes(
            agentes={
                "revisor-demo": perfil(capacidades=["delegacion"], delega=["spice-implementador"]),
            },
            roles={"spice": "spice-implementador", "spice-revisor": "revisor-demo"},
        )
        for cliente in CLIENTES:
            with self.subTest(cliente=cliente):
                fallo = self.ejecutar(cliente=cliente, exito=False)
                self.assertIn("ciclo de delegación", fallo)
                self.assertIn("spice-implementador", fallo)
                self.assertIn("revisor-demo", fallo)

    def test_restriccion_de_publicacion_llega_al_flujo_y_a_los_roles(self):
        self.preferencias_comunes(politicas={"publicacion": True})
        host = self.escribir(self.base / "host.json", {
            "version": 1, "tipo": "politica", "comun": {"acciones": {"publicacion": False}},
        })
        for cliente in CLIENTES:
            with self.subTest(cliente=cliente):
                base = self.ejecutar(cliente=cliente)
                bloqueado = self.ejecutar(cliente=cliente, args=("--politica-host", str(host)))
                ruta_pr = "skills/sp-pr/SKILL.md" if cliente == "codex" else "commands/sp-pr.md"
                self.assertIn(ruta_pr, base["archivos"])
                self.assertNotIn(ruta_pr, bloqueado["archivos"])
                self.assertNotIn("sp-pr", bloqueado["flujos"])
                self.assertFalse(bloqueado["configuracion"]["flujos"]["sp-pr"])
                extension = ".toml" if cliente == "codex" else ".md"
                principal = {"opencode": "agents/spice.md", "claude": "output-styles/spicenode.md",
                             "codex": "AGENTS.spicenode.md"}[cliente]
                for ruta in (f"agents/spice-git{extension}", f"agents/spice-implementador{extension}", principal):
                    contenido = bloqueado["archivos"][ruta]["contenido"]
                    self.assertIn("aunque el usuario lo autorice", contenido)
                    self.assertNotIn("push y PR solo con autorización", contenido)
                    self.assertNotIn("publicación es cosa de", contenido)
                git = bloqueado["archivos"][f"agents/spice-git{extension}"]["contenido"]
                self.assertIn("Publicación suspendida", git)
                self.assertNotIn("ese documento manda sobre estas reglas", git)

    def test_perfiles_omitidos_y_flujos_inactivos_no_se_anuncian(self):
        base = self.ejecutar()
        flujos = {**dict.fromkeys(base["flujos"], False), "sp-breve": True}
        self.preferencias_comunes(flujos=flujos)
        for cliente, ruta in (("claude", "output-styles/spicenode.md"), ("codex", "AGENTS.spicenode.md")):
            with self.subTest(cliente=cliente):
                contenido = self.ejecutar(cliente=cliente)["archivos"][ruta]["contenido"]
                self.assertNotIn("$sp-inicio", contenido)
                self.assertNotIn("/sp-inicio", contenido)
                self.assertIn("flujo sp-inicio está desactivado", contenido)
                self.preferencias_comunes(
                    flujos=dict.fromkeys(base["flujos"], False),
                    agentes={"spice": {"activo": False}},
                )
                self.assertNotIn(ruta, self.ejecutar(cliente=cliente)["archivos"])
                self.preferencias_comunes(
                    flujos=flujos, agentes={"editor-demo": perfil()}, roles={"spice": "editor-demo"},
                )
                self.assertNotIn(ruta, self.ejecutar(cliente=cliente)["archivos"])
                self.preferencias_comunes(flujos=flujos)

    def test_reasigna_el_nombre_git_en_instrucciones_de_implementacion(self):
        self.preferencias_comunes(
            agentes={"editor-demo": perfil("git-demo"), "spice-git": {"activo": False}},
            roles={"spice-git": "editor-demo"},
        )
        for cliente in CLIENTES:
            with self.subTest(cliente=cliente):
                extension = ".toml" if cliente == "codex" else ".md"
                ruta = f"agents/spice-implementador{extension}"
                instrucciones = self.ejecutar(cliente=cliente)["archivos"][ruta]["contenido"]
                self.assertIn("`git-demo`", instrucciones)
                self.assertNotIn("spice-git", instrucciones)

    def test_inventario_protege_tambien_los_perfiles_del_paquete(self):
        for cliente in CLIENTES:
            with self.subTest(cliente=cliente):
                inventario = self.escribir(self.base / "host.json", {
                    "version": 1, "cliente": cliente, "agentes": ["SPICE-REVISOR"],
                })
                fallo = self.ejecutar(cliente=cliente, args=("--inventario-host", str(inventario)), exito=False)
                self.assertIn("agente del paquete ya existe", fallo)

    def test_nombres_reservados_yaml_son_escalares_de_texto(self):
        for nombre in ("null", "true", "false"):
            self.preferencias_comunes(agentes={"analista-demo": perfil(nombre)}, roles={"spice-revisor": "analista-demo"})
            with self.subTest(nombre=nombre):
                opencode = self.ejecutar(cliente="opencode")
                self.assertIn(f'agent: "{nombre}"\n', opencode["archivos"]["commands/sp-revisar.md"]["contenido"])
                claude = self.ejecutar(cliente="claude")
                self.assertIn(f'name: "{nombre}"\n', claude["archivos"][f"agents/{nombre}.md"]["contenido"])

    def test_un_flujo_no_amplia_los_destinos_declarados_por_su_agente(self):
        for destinos in ([], ["spice-explorador"]):
            capacidades = ["lectura", "delegacion"] if destinos else ["lectura"]
            self.preferencias_comunes(
                agentes={"actor-demo": perfil(capacidades=capacidades, delega=destinos)},
                roles={"spice": "actor-demo"},
            )
            for cliente in CLIENTES:
                with self.subTest(destinos=destinos, cliente=cliente):
                    plan = self.ejecutar(cliente=cliente)
                    archivos = plan["archivos"]
                    pendientes = ["spice-cronista", "spice-revisor"]
                    if not destinos:
                        pendientes.insert(1, "spice-explorador")
                    self.assertEqual(plan["delegaciones_pendientes"]["sp-tarea"], pendientes)
                    if cliente == "codex":
                        agente = tomllib.loads(archivos["agents/actor-demo.toml"]["contenido"])["developer_instructions"]
                        flujo = archivos["skills/sp-tarea/SKILL.md"]["contenido"]
                    else:
                        agente = archivos["agents/actor-demo.md"]["contenido"]
                        flujo = archivos["commands/sp-tarea.md"]["contenido"]
                    if destinos:
                        self.assertEqual(agente.count("spice-explorador"), 1)
                        self.assertIn("spice-explorador", flujo)
                    else:
                        self.assertIn("Realiza el trabajo sin delegar", agente)
                        self.assertNotIn("spice-explorador", agente + flujo)
                    self.assertIn("delegaciones quedan pendientes", flujo)
                    for nombre in ("spice-revisor", "spice-cronista"):
                        self.assertNotIn(nombre, agente + flujo)

    def test_mencionar_al_responsable_git_no_crea_una_arista_de_delegacion(self):
        self.preferencias_comunes(
            agentes={"gestor-demo": perfil(capacidades=["delegacion"], delega=["spice-implementador"])},
            roles={"spice-git": "gestor-demo"},
        )
        for cliente in CLIENTES:
            with self.subTest(cliente=cliente):
                plan = self.ejecutar(cliente=cliente)
                extension = ".toml" if cliente == "codex" else ".md"
                implementador = plan["archivos"][f"agents/spice-implementador{extension}"]["contenido"]
                gestor = plan["archivos"][f"agents/gestor-demo{extension}"]["contenido"]
                self.assertIn("publicación es cosa de `gestor-demo`", implementador)
                self.assertIn("Delega solo en estos agentes del plan: `spice-implementador`.", gestor)

    def test_opencode_permite_seleccion_directa_pero_no_delegar_con_la_herramienta_a_primary(self):
        plan = self.ejecutar(cliente="opencode")
        self.assertEqual(plan["flujos"]["sp-breve"]["modo"], "directo")
        self.assertIn("agent: spice\nsubagent: false\n", plan["archivos"]["commands/sp-breve.md"]["contenido"])
        self.assertIn("mode: primary", plan["archivos"]["agents/spice.md"]["contenido"])
        self.preferencias_comunes(agentes={
            "actor-demo": perfil(capacidades=["delegacion"], delega=["spice"]),
        })
        fallo = self.ejecutar(cliente="opencode", exito=False)
        self.assertIn("delega[0]", fallo)
        self.assertIn("sin perfil invocable", fallo)

    def test_regenerar_paquete_conserva_perfil_privado_y_asignacion(self):
        copia = self.base / "paquete"
        copia.mkdir()
        for carpeta in ("metodo", "scripts", "config", *CLIENTES):
            shutil.copytree(REPO / carpeta, copia / carpeta, ignore=shutil.ignore_patterns("__pycache__"))
        archivo = self.ejecutar("ruta-privada")
        archivo.parent.mkdir()
        self.escribir(archivo, {"version": 1, "tipo": "preferencias", "comun": {
            "agentes": {"analista-demo": perfil("privado-demo")},
            "roles": {"spice-revisor": "analista-demo"},
        }})
        antes = archivo.read_bytes(), archivo.stat().st_mtime_ns
        script = copia / "scripts/configuracion.py"
        self.assertEqual(self.ejecutar(script=script)["asignaciones"]["spice-revisor"], "privado-demo")
        metodo = copia / "metodo/roles/spice-revisor.md"
        with metodo.open("a", encoding="utf-8") as salida:
            salida.write("\nTexto nuevo del paquete.\n")
        proceso = subprocess.run([sys.executable, "-B", "-X", "utf8", str(copia / "scripts/generar-versiones.py")],
                                 capture_output=True, encoding="utf-8", check=False)
        self.assertEqual(proceso.returncode, 0, proceso.stderr)
        plan = self.ejecutar(script=script)
        self.assertEqual(plan["asignaciones"]["spice-revisor"], "privado-demo")
        self.assertNotIn("Texto nuevo del paquete", plan["archivos"]["agents/privado-demo.toml"]["contenido"])
        self.assertEqual((archivo.read_bytes(), archivo.stat().st_mtime_ns), antes)


if __name__ == "__main__":
    unittest.main()
