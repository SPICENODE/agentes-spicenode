#!/usr/bin/env sh
# Instala el mod SPICENODE para OpenCode (agentes, comandos y skills).
#
#   ./instalar.sh                    # en el proyecto de la carpeta actual
#   ./instalar.sh ~/ruta/proyecto    # en otro proyecto
#   ./instalar.sh --global           # para todos tus proyectos
#   ./instalar.sh --global --desinstalar
set -eu

ORIGEN="$(cd "$(dirname "$0")" && pwd)/.opencode"
[ -d "$ORIGEN" ] || { echo "No encuentro $ORIGEN" >&2; exit 1; }

GLOBAL=0
DESINSTALAR=0
PROYECTO="$(pwd)"
for arg in "$@"; do
  case "$arg" in
    --global) GLOBAL=1 ;;
    --desinstalar) DESINSTALAR=1 ;;
    -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
    *) PROYECTO="$arg" ;;
  esac
done

if [ "$GLOBAL" -eq 1 ]; then
  DESTINO="${XDG_CONFIG_HOME:-$HOME/.config}/opencode"
else
  [ -d "$PROYECTO" ] || { echo "La carpeta del proyecto no existe: $PROYECTO" >&2; exit 1; }
  DESTINO="$(cd "$PROYECTO" && pwd)/.opencode"
fi

SKILLS="cavernicola contexto-por-capas fragmentacion examen-proyecto"

if [ "$DESINSTALAR" -eq 1 ]; then
  rm -f "$DESTINO"/agents/spice*.md "$DESTINO"/commands/sp-*.md
  for s in $SKILLS; do rm -rf "$DESTINO/skills/$s"; done
  echo "SPICENODE desinstalado de $DESTINO"
  exit 0
fi

mkdir -p "$DESTINO/agents" "$DESTINO/commands" "$DESTINO/skills"
cp "$ORIGEN"/agents/spice*.md "$DESTINO/agents/"
cp "$ORIGEN"/commands/sp-*.md "$DESTINO/commands/"
for s in $SKILLS; do
  rm -rf "$DESTINO/skills/$s"
  cp -R "$ORIGEN/skills/$s" "$DESTINO/skills/"
done

AG=$(ls "$DESTINO"/agents/spice*.md | wc -l | tr -d ' ')
CO=$(ls "$DESTINO"/commands/sp-*.md | wc -l | tr -d ' ')
echo ""
echo "  SPICENODE instalado en $DESTINO"
echo "  $AG agentes · $CO comandos · 4 skills"
echo ""
echo "  Siguiente paso: abre OpenCode en tu proyecto y escribe  /sp-inicio"
echo ""
