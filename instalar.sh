#!/usr/bin/env sh
# Instalador único de SPICENODE. Detecta qué asistentes tienes (OpenCode, Claude Code, Codex)
# e instala el método en cada uno.
#
#   ./instalar.sh --global                       # todas las herramientas detectadas, para todos tus proyectos
#   ./instalar.sh --global --tema --ajustes      # además: tema en OpenCode y barra de estado en Claude Code
#   ./instalar.sh ~/ruta/proyecto                # solo en un proyecto
#   ./instalar.sh --global --solo claude,codex   # elegir herramientas
#   ./instalar.sh --global --actualizar          # descargar la última versión y reinstalar
#   ./instalar.sh --global --desinstalar         # quitarlo de todas
set -eu

RAIZ="$(cd "$(dirname "$0")" && pwd)"
GLOBAL=0; TEMA=0; AJUSTES=0; ACTUALIZAR=0; DESINSTALAR=0; TODAS=0; SOLO=""; PROYECTO="$(pwd)"
while [ $# -gt 0 ]; do
  case "$1" in
    --global) GLOBAL=1 ;;
    --tema) TEMA=1 ;;
    --ajustes) AJUSTES=1 ;;
    --actualizar) ACTUALIZAR=1 ;;
    --desinstalar) DESINSTALAR=1 ;;
    --todas) TODAS=1 ;;
    --solo) shift; SOLO="${1:-}" ;;
    --solo=*) SOLO="${1#--solo=}" ;;
    -h|--help) sed -n '2,11p' "$0"; exit 0 ;;
    *) PROYECTO="$1" ;;
  esac
  shift
done

if [ "$ACTUALIZAR" -eq 1 ]; then
  echo "Descargando la última versión..."
  git -C "$RAIZ" pull --ff-only || { echo "No se pudo actualizar. Revisa si tienes cambios locales en $RAIZ" >&2; exit 1; }
fi

nombre() { case "$1" in opencode) echo "OpenCode" ;; claude) echo "Claude Code" ;; codex) echo "Codex" ;; esac; }
carpeta() {
  case "$1" in
    opencode) echo "${XDG_CONFIG_HOME:-$HOME/.config}/opencode" ;;
    claude) echo "$HOME/.claude" ;;
    codex) echo "${CODEX_HOME:-$HOME/.codex}" ;;
  esac
}
estado() {
  if command -v "$1" >/dev/null 2>&1; then echo "detectado"
  elif [ -d "$(carpeta "$1")" ]; then echo "configuración encontrada"
  else echo "no encontrado"; fi
}

ELEGIDAS=""
if [ -n "$SOLO" ]; then
  for h in $(echo "$SOLO" | tr ',' ' '); do
    case "$h" in opencode|claude|codex) ELEGIDAS="$ELEGIDAS $h" ;; *) echo "Herramienta desconocida: $h. Usa opencode, claude o codex." >&2; exit 1 ;; esac
  done
elif [ "$TODAS" -eq 1 ]; then
  ELEGIDAS="opencode claude codex"
else
  for h in opencode claude codex; do
    [ "$(estado "$h")" = "no encontrado" ] || ELEGIDAS="$ELEGIDAS $h"
  done
fi

echo ""
echo "  SPICENODE"
for h in opencode claude codex; do
  case " $ELEGIDAS " in *" $h "*) m="[x]" ;; *) m="[ ]" ;; esac
  printf '  %s %-12s %s\n' "$m" "$(nombre "$h")" "$(estado "$h")"
done
echo ""

if [ -z "$(echo "$ELEGIDAS" | tr -d ' ')" ]; then
  echo "No he encontrado OpenCode, Claude Code ni Codex."
  echo "Instala alguno, o fuerza la instalación con --todas o --solo opencode,claude,codex."
  exit 1
fi

RESUMEN=""
FALLOS=0
for h in $ELEGIDAS; do
  set --
  if [ "$GLOBAL" -eq 1 ]; then set -- --global; else set -- "$PROYECTO"; fi
  [ "$DESINSTALAR" -eq 1 ] && set -- "$@" --desinstalar
  [ "$TEMA" -eq 1 ] && [ "$h" = "opencode" ] && set -- "$@" --tema
  [ "$AJUSTES" -eq 1 ] && [ "$h" = "claude" ] && set -- "$@" --ajustes
  echo "---- $(nombre "$h") ----"
  if sh "$RAIZ/$h/instalar.sh" "$@"; then
    RESUMEN="$RESUMEN$(printf '  %-12s ok' "$(nombre "$h")")
"
  else
    RESUMEN="$RESUMEN$(printf '  %-12s error' "$(nombre "$h")")
"
    FALLOS=1
  fi
done

echo "---- Resumen ----"
printf '%s' "$RESUMEN"
if [ "$DESINSTALAR" -eq 0 ]; then
  echo ""
  echo "  Primer paso en tu proyecto:  /sp-inicio  (en Codex:  \$sp-inicio)"
fi
echo ""
exit "$FALLOS"
