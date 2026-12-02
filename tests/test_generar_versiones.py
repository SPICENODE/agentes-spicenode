import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest


REPO = Path(__file__).resolve().parents[1]
CLIENTES = ("opencode", "claude", "codex")


class GeneradorTests(unittest.TestCase):
    def setUp(self):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.repo = Path(temporal.name)
        for carpeta in ("metodo", "scripts", *CLIENTES):
            shutil.copytree(REPO / carpeta, self.repo / carpeta, ignore=shutil.ignore_patterns("__pycache__"))

    def ejecutar(self, *args, codigo=0):
        proceso = subprocess.run(
            [sys.executable, "-X", "utf8", "scripts/generar-versiones.py", *args],
            cwd=self.repo, capture_output=True, encoding="utf-8", check=False,
        )
        self.assertEqual(proceso.returncode, codigo, proceso.stdout + proceso.stderr)
        return proceso.stdout + proceso.stderr

    def snapshot(self):
        return {archivo.relative_to(self.repo): (archivo.read_bytes(), archivo.stat().st_mtime_ns)
                for archivo in self.repo.rglob("*") if archivo.is_file()}

    def cargar_json(self, ruta):
        return json.loads((self.repo / ruta).read_text(encoding="utf-8"))

    def guardar_json(self, ruta, contenido):
        (self.repo / ruta).write_text(json.dumps(contenido), encoding="utf-8")

    def test_formatos_de_los_tres_clientes(self):
        self.ejecutar("--check")
        fixtures = json.loads((REPO / "tests/fixtures/adaptadores.json").read_text(encoding="utf-8"))
        for cliente, archivos in fixtures.items():
            for ruta, fragmentos in archivos.items():
                with self.subTest(cliente=cliente, ruta=ruta):
                    texto = (self.repo / cliente / ruta).read_text(encoding="utf-8")
                    for fragmento in fragmentos:
                        self.assertIn(fragmento, texto)
                    self.assertNotIn("{{", texto)
        revisa = tomllib.loads((self.repo / "codex/agents/spice-revisor.toml").read_text(encoding="utf-8"))
        self.assertEqual(set(revisa), {"name", "description", "developer_instructions"})
        self.assertEqual(revisa["name"], "spice-revisor")
        self.assertIn("CHANGES_REQUESTED", revisa["developer_instructions"])

    def test_determinismo_y_check_sin_escrituras(self):
        fuente = self.repo / "metodo/comandos/sp-tarea.md"
        with fuente.open("a", encoding="utf-8") as salida:
            salida.write("\nAdjunta la evidencia de aceptación.\n")
        manual = self.repo / "codex/skills/mi-propia-skill/SKILL.md"
        manual.parent.mkdir(parents=True)
        manual.write_text("Personalización", encoding="utf-8")
        inicial = self.snapshot()
        self.assertIn("Artefactos sin actualizar", self.ejecutar("--check", codigo=1))
        self.assertEqual(inicial, self.snapshot())
        self.ejecutar()
        generado = self.snapshot()
        for ruta in (
            "opencode/commands/sp-tarea.md", "claude/commands/sp-tarea.md", "codex/skills/sp-tarea/SKILL.md",
        ):
            self.assertIn("Adjunta la evidencia", (self.repo / ruta).read_text(encoding="utf-8"))
        for ruta in (
            "opencode/themes/spicenode.json", "opencode/plugins/spicenode/tui.tsx",
            "claude/.claude-plugin/plugin.json", "claude/statusline/spicenode.ps1",
            "claude/instalar.ps1", "codex/skills/mi-propia-skill/SKILL.md",
        ):
            self.assertEqual(inicial[Path(ruta)], generado[Path(ruta)])
        self.ejecutar()
        self.ejecutar("--check")
        self.assertEqual(generado, self.snapshot())

    def test_colision_con_edicion_local_aborta_antes_de_escribir(self):
        generado = self.repo / "codex/skills/sp-tarea/SKILL.md"
        generado.write_text("Mi variante local\n", encoding="utf-8")
        fuente = self.repo / "metodo/comandos/sp-revisar.md"
        with fuente.open("a", encoding="utf-8") as salida:
            salida.write("\nCambio que requeriría actualizar tres clientes.\n")
        inicial = self.snapshot()
        for args in ((), ("--check",)):
            mensaje = self.ejecutar(*args, codigo=2)
            self.assertIn("artefactos personalizados", mensaje)
            self.assertIn("codex/skills/sp-tarea/SKILL.md", mensaje)
            self.assertEqual(inicial, self.snapshot())

    def test_capacidad_obligatoria_ausente_y_alternativa_de_preguntas(self):
        ruta = "scripts/adaptadores/claude.json"
        perfil = self.cargar_json(ruta)
        perfil["capacidades"]["permisos"] = None
        self.guardar_json(ruta, perfil)
        inicial = self.snapshot()
        self.assertIn("falta la capacidad requerida permisos", self.ejecutar(codigo=2))
        self.assertEqual(inicial, self.snapshot())
        perfil["capacidades"]["permisos"] = "tools y allowed-tools nativos; aplicacion no verificada"
        perfil["capacidades"]["preguntas"] = None
        self.guardar_json(ruta, perfil)
        self.ejecutar()
        examen = (self.repo / "claude/commands/sp-inicio.md").read_text(encoding="utf-8")
        self.assertIn("un único mensaje con las preguntas numeradas", examen)
        self.assertNotIn("AskUserQuestion", examen)

    def test_referencia_de_rol_o_plantilla_invalida(self):
        ruta = "metodo/catalogo.json"
        original = self.cargar_json(ruta)
        catalogo = self.cargar_json(ruta)
        catalogo["comandos"]["sp-inicio"]["rol"] = "spice-inventado"
        self.guardar_json(ruta, catalogo)
        inicial = self.snapshot()
        self.assertIn("referencia de rol desconocida", self.ejecutar(codigo=2))
        self.assertEqual(inicial, self.snapshot())

        original["skills"]["examen-proyecto"]["referencias"].remove("references/plantillas/instrucciones.md")
        self.guardar_json(ruta, original)
        inicial = self.snapshot()
        self.assertIn("referencias sin declarar", self.ejecutar(codigo=2))
        self.assertEqual(inicial, self.snapshot())

    def test_json_y_marcador_invalidos(self):
        perfil = self.repo / "scripts/adaptadores/opencode.json"
        original = perfil.read_bytes()
        perfil.write_text('{"capacidades": {}, "capacidades": {}}', encoding="utf-8")
        inicial = self.snapshot()
        self.assertIn("clave duplicada", self.ejecutar(codigo=2))
        self.assertEqual(inicial, self.snapshot())

        perfil.write_bytes(original)
        referencia = self.repo / "metodo/comandos/sp-retomar.md"
        with referencia.open("a", encoding="utf-8") as salida:
            salida.write("\n{{consulta:desconocida}}\n")
        inicial = self.snapshot()
        self.assertIn("marcador o referencia inválida {{consulta:desconocida}}", self.ejecutar(codigo=2))
        self.assertEqual(inicial, self.snapshot())

    def test_tabla_de_plantillas_rechaza_un_nombre_inexistente(self):
        skill = self.repo / "metodo/skills/examen-proyecto/SKILL.md"
        texto = skill.read_text(encoding="utf-8").replace("`CONTEXT.md`", "`CONTETX.md`", 1)
        skill.write_text(texto, encoding="utf-8")
        inicial = self.snapshot()
        mensaje = self.ejecutar(codigo=2)
        self.assertIn("referencias sin declarar: references/plantillas/CONTETX.md", mensaje)
        self.assertEqual(inicial, self.snapshot())

    def test_tabla_de_plantillas_valida_filas_antes_del_marcador(self):
        skill = self.repo / "metodo/skills/examen-proyecto/SKILL.md"
        texto = skill.read_text(encoding="utf-8").replace(
            "{{plantillas-instrucciones}}",
            "| `NUEVA.md` | `docs/NUEVA.md` |\n{{plantillas-instrucciones}}",
        )
        skill.write_text(texto, encoding="utf-8")
        inicial = self.snapshot()
        mensaje = self.ejecutar(codigo=2)
        self.assertIn("referencias sin declarar: references/plantillas/NUEVA.md", mensaje)
        self.assertEqual(inicial, self.snapshot())

    def test_skill_como_referencia_se_genera_en_los_tres_clientes(self):
        ruta = "metodo/catalogo.json"
        catalogo = self.cargar_json(ruta)
        referencia = "references/SKILL.md"
        catalogo["skills"]["examen-proyecto"]["referencias"].append(referencia)
        self.guardar_json(ruta, catalogo)
        relativa = Path("skills/examen-proyecto") / referencia
        (self.repo / "metodo" / relativa).write_text("# Apéndice de referencia\n", encoding="utf-8")
        with (self.repo / "metodo/skills/examen-proyecto/SKILL.md").open("a", encoding="utf-8") as salida:
            salida.write("\nConsulta `references/SKILL.md`.\n")

        self.ejecutar()
        for cliente in CLIENTES:
            with self.subTest(cliente=cliente):
                generado = self.repo / cliente / relativa
                self.assertEqual(generado.read_text(encoding="utf-8"), "# Apéndice de referencia\n")
        self.ejecutar("--check")

    def test_dos_referencias_no_pueden_generar_la_misma_plantilla(self):
        ruta = "metodo/catalogo.json"
        catalogo = self.cargar_json(ruta)
        referencia = "references/plantillas/AGENTS.md"
        catalogo["skills"]["examen-proyecto"]["referencias"].append(referencia)
        self.guardar_json(ruta, catalogo)
        (self.repo / "metodo/skills/examen-proyecto" / referencia).write_text("Otra plantilla", encoding="utf-8")
        inicial = self.snapshot()
        self.assertIn("opencode: colisión entre rutas de salida", self.ejecutar(codigo=2))
        self.assertEqual(inicial, self.snapshot())

    def test_metadatos_rechazan_referencias_y_marcadores_multilinea(self):
        ruta = "metodo/catalogo.json"
        for campo, marcador, mensaje in (
            ("uso", "{{comando:sp-noexiste}}", "marcador o referencia inválida {{comando:sp-noexiste}}"),
            ("descripcion", "{{introduccion}}", "marcador no permitido en un escalar: introduccion"),
        ):
            with self.subTest(campo=campo):
                catalogo = self.cargar_json(ruta)
                original = catalogo["comandos"]["sp-inicio"][campo]
                catalogo["comandos"]["sp-inicio"][campo] = marcador
                self.guardar_json(ruta, catalogo)
                inicial = self.snapshot()
                salida = self.ejecutar(codigo=2)
                self.assertIn(f"catalogo.json:comandos/sp-inicio/{campo}", salida)
                self.assertIn(mensaje, salida)
                self.assertEqual(inicial, self.snapshot())
                catalogo["comandos"]["sp-inicio"][campo] = original
                self.guardar_json(ruta, catalogo)

    def test_perfiles_rechazan_capacidades_de_otro_cliente(self):
        ruta = "scripts/adaptadores/codex.json"
        for capacidad, modo in (
            ("permisos", "tools y allowed-tools nativos; aplicacion no verificada"),
            ("preguntas", "nativa con alternativa conversacional"),
        ):
            with self.subTest(capacidad=capacidad):
                perfil = self.cargar_json(ruta)
                original = perfil["capacidades"][capacidad]
                perfil["capacidades"][capacidad] = modo
                self.guardar_json(ruta, perfil)
                inicial = self.snapshot()
                self.assertIn(f"codex: modo incompatible de {capacidad}", self.ejecutar(codigo=2))
                self.assertEqual(inicial, self.snapshot())
                perfil["capacidades"][capacidad] = original
                self.guardar_json(ruta, perfil)

    def test_perfiles_opencode_rechazan_la_accion_bash_de_v1(self):
        ruta = "scripts/adaptadores/opencode.json"
        perfil = self.cargar_json(ruta)
        perfil["roles"]["spice-cronista"]["permissions"][0][0] = "bash"
        self.guardar_json(ruta, perfil)
        inicial = self.snapshot()
        self.assertIn("opencode/spice-cronista: permissions inválido", self.ejecutar(codigo=2))
        self.assertEqual(inicial, self.snapshot())

    def test_adopta_una_salida_identica_sin_reescribirla(self):
        inventario = "scripts/artefactos-generados.json"
        relativa = "claude/commands/sp-breve.md"
        datos = self.cargar_json(inventario)
        del datos[relativa]
        self.guardar_json(inventario, datos)
        inicial = self.snapshot()
        self.ejecutar()
        self.assertIn(relativa, self.cargar_json(inventario))
        self.assertEqual(inicial[Path(relativa)], self.snapshot()[Path(relativa)])
        self.ejecutar("--check")

    def test_artefacto_ausente_se_puede_recuperar(self):
        ruta = self.repo / "opencode/commands/sp-breve.md"
        contenido = ruta.read_bytes()
        ruta.unlink()
        self.ejecutar("--check", codigo=1)
        self.assertFalse(ruta.exists())
        self.ejecutar()
        self.assertEqual(ruta.read_bytes(), contenido)


if __name__ == "__main__":
    unittest.main()
