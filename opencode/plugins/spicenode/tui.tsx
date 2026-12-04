/** @jsxImportSource @opentui/solid */
// Plugin de interfaz SPICENODE para OpenCode 2.x.
// OpenCode transpila este archivo y aporta @opencode/plugin/tui y @opentui/solid:
// no hace falta instalar dependencias.
import { Plugin } from "@opencode/plugin/tui"
import { existsSync, readFileSync } from "node:fs"
import { join } from "node:path"

const ROJO = "#e5394f"
const ROJO_SUAVE = "#ff8391"
const GRIS = "#a69e9b"
const AMBAR = "#f0b03a"

type Estado = {
  preparado: boolean
  relevo: string | undefined
}

function leer(ruta: string): string | undefined {
  try {
    return existsSync(ruta) ? readFileSync(ruta, "utf8") : undefined
  } catch {
    return undefined
  }
}

function estado(directorio: string): Estado {
  const relevo = leer(join(directorio, "docs", "RELEVO.md"))
  const pendiente = relevo && !/sin relevo pendiente/i.test(relevo) ? relevo.trim() : undefined
  return {
    // AGENTS.md cuenta como preparado si tiene contenido propio, no solo el bloque del método.
    preparado: (leer(join(directorio, "AGENTS.md")) ?? "")
      .replace(/<!-- spicenode:inicio -->[\s\S]*?<!-- spicenode:fin -->/g, "")
      .trim().length > 0,
    relevo: pendiente,
  }
}

const CHULETA = [
  "/sp-inicio [idea]   Examen del proyecto y documentación por capas",
  "/sp-spec SP-xx      Especificar una historia y aprobarla (SDD)",
  "/sp-rapida SP-xx    Cambio sencillo, sin subagentes",
  "/sp-tarea SP-xx     Trabajar una historia con su contexto justo",
  "/sp-buscar <qué>    Localizar código (ruta:línea)",
  "/sp-revisar         Revisión del diff con veredicto",
  "/sp-pr [#issue]     Rama, commits y PR (pide permiso)",
  "/sp-registro        Registrar la sesión en docs/AI_LOG.md",
  "/sp-relevo          Cerrar antes de quedarse sin tokens",
  "/sp-retomar         Continuar desde docs/RELEVO.md",
  "/sp-breve [nivel]   Modo cavernícola: lite, normal, ultra, off",
].join("\n")

export default Plugin.define({
  id: "spicenode",
  setup(context) {
    const directorio = context.location?.directory ?? process.cwd()
    const limpiar: Array<() => void> = []
    const seguro = (paso: () => void) => {
      try {
        paso()
      } catch (error) {
        console.error("[spicenode] ", error)
      }
    }

    // 1 · Marca en el pie de la pantalla de inicio y del cuadro de texto.
    const Marca = () => {
      const e = estado(directorio)
      return (
        <text fg={GRIS}>
          <span style={{ fg: ROJO }}>◆ SPICENODE</span>
          {e.relevo ? <span style={{ fg: AMBAR }}> · relevo pendiente</span> : null}
          {!e.preparado ? <span style={{ fg: ROJO_SUAVE }}> · /sp-inicio</span> : null}
        </text>
      )
    }
    seguro(() => limpiar.push(context.ui.slot({ append: "home.footer.status", render: () => <Marca /> })))
    seguro(() => limpiar.push(context.ui.slot({ append: "prompt.footer.status", render: () => <Marca /> })))

    // 2 · Aviso al arrancar según el estado del proyecto.
    seguro(() => {
      const e = estado(directorio)
      if (e.relevo) {
        context.ui.toast.show({
          title: "SPICENODE",
          message: "Hay un relevo pendiente. Escribe /sp-retomar para continuar.",
          variant: "warning",
        })
      } else if (!e.preparado) {
        context.ui.toast.show({
          title: "SPICENODE",
          message: "Proyecto sin preparar. Empieza con /sp-inicio.",
          variant: "info",
        })
      } else {
        context.ui.toast.show({ title: "SPICENODE", message: "Método activo.", variant: "success" })
      }
    })

    // 3 · Entradas en la paleta de comandos (Ctrl+P).
    seguro(() =>
      context.keymap.layer(() => ({
        commands: [
          {
            id: "spicenode.chuleta",
            title: "SPICENODE: chuleta de comandos",
            group: "SPICENODE",
            palette: true,
            run: () => {
              void context.ui.dialog.alert({ title: "SPICENODE · comandos", message: CHULETA })
            },
          },
          {
            id: "spicenode.relevo",
            title: "SPICENODE: ver relevo pendiente",
            group: "SPICENODE",
            palette: true,
            run: () => {
              const e = estado(directorio)
              const texto = e.relevo ? e.relevo.slice(0, 1800) : "Sin relevo pendiente."
              void context.ui.dialog.alert({ title: "SPICENODE · docs/RELEVO.md", message: texto })
            },
          },
        ],
      })),
    )

    return () => {
      for (const quitar of limpiar) seguro(quitar)
    }
  },
})
