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
#   ./instalar.sh --desactivar                   # apagarlo recordando cómo estaba instalado
#   ./instalar.sh --activar                      # volver a encenderlo con las mismas opciones
set -eu

RAIZ="$(cd "$(dirname "$0")" && pwd)"
GLOBAL=0; TEMA=0; AJUSTES=0; ACTUALIZAR=0; DESINSTALAR=0; TODAS=0; SOLO=""; PROYECTO="$(pwd)"
DESACTIVAR=0; ACTIVAR=0; SOLO_DESACTIVAR=0
while [ $# -gt 0 ]; do
  case "$1" in
    --global) GLOBAL=1 ;;
    --tema) TEMA=1 ;;
    --ajustes) AJUSTES=1 ;;
    --actualizar) ACTUALIZAR=1 ;;
    --desinstalar) DESINSTALAR=1 ;;
    --desactivar) DESACTIVAR=1 ;;
    --activar) ACTIVAR=1 ;;
    --todas) TODAS=1 ;;
    --solo) shift; SOLO="${1:-}" ;;
    --solo=*) SOLO="${1#--solo=}" ;;
    -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
    *) PROYECTO="$1" ;;
  esac
  shift
done

# Estado de la última instalación, para --desactivar / --activar.
ESTADO="$HOME/.spicenode/instalacion.conf"
leer_estado() { sed -n "s/^$1=//p" "$ESTADO" | head -n 1; }
guardar_estado() {
  mkdir -p "$(dirname "$ESTADO")"
  printf 'GLOBAL=%s\nPROYECTO=%s\nHERRAMIENTAS=%s\nTEMA=%s\nAJUSTES=%s\nACTIVO=%s\n' \
    "$GLOBAL" "$PROYECTO" "$(echo $ELEGIDAS)" "$TEMA" "$AJUSTES" "$1" > "$ESTADO"
}

if [ "$DESACTIVAR" -eq 1 ] || [ "$ACTIVAR" -eq 1 ]; then
  [ "$DESACTIVAR" -eq 1 ] && [ "$ACTIVAR" -eq 1 ] && { echo "Usa --desactivar o --activar, no los dos." >&2; exit 1; }
  [ -f "$ESTADO" ] || { echo "No hay una instalación registrada. Instala primero, por ejemplo: ./instalar.sh --global" >&2; exit 1; }
  GLOBAL=$(leer_estado GLOBAL); PROYECTO=$(leer_estado PROYECTO)
  SOLO=$(leer_estado HERRAMIENTAS | tr ' ' ',')
  TEMA=$(leer_estado TEMA); AJUSTES=$(leer_estado AJUSTES)
  if [ "$DESACTIVAR" -eq 1 ]; then
    [ "$(leer_estado ACTIVO)" = "0" ] && { echo "SPICENODE ya está desactivado. Usa --activar para encenderlo."; exit 0; }
    DESINSTALAR=1; SOLO_DESACTIVAR=1
  elif [ "$(leer_estado ACTIVO)" = "1" ]; then
    echo "SPICENODE ya está activado. Reinstalando con las mismas opciones..."
  fi
fi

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
if [ "$FALLOS" -eq 0 ]; then
  if [ "$SOLO_DESACTIVAR" -eq 1 ]; then
    guardar_estado 0
    echo ""
    echo "  SPICENODE desactivado. Para encenderlo:  ./instalar.sh --activar"
  elif [ "$DESINSTALAR" -eq 1 ]; then
    rm -f "$ESTADO"
  else
    guardar_estado 1
    echo ""
    echo "  Primer paso en tu proyecto:  /sp-inicio  (en Codex:  \$sp-inicio)"
    echo "  Para apagarlo sin perder la configuración:  ./instalar.sh --desactivar"
  fi
fi
echo ""
exit "$FALLOS"
