#!/usr/bin/env sh
# Instala el mod SPICENODE para OpenCode: agentes, comandos, skills, tema y plugin de interfaz.
#
#   ./instalar.sh --global --tema        # para todos tus proyectos y activa el tema
#   ./instalar.sh --global               # para todos tus proyectos
#   ./instalar.sh ~/ruta/proyecto        # solo en un proyecto
#   ./instalar.sh --global --actualizar  # descarga la última versión y reinstala
#   ./instalar.sh --global --desinstalar # quitarlo
set -eu

RAIZ="$(cd "$(dirname "$0")" && pwd)"
ORIGEN="$RAIZ/.opencode"

GLOBAL=0
TEMA=0
ACTUALIZAR=0
DESINSTALAR=0
PROYECTO="$(pwd)"
for arg in "$@"; do
  case "$arg" in
    --global) GLOBAL=1 ;;
    --tema) TEMA=1 ;;
    --actualizar) ACTUALIZAR=1 ;;
    --desinstalar) DESINSTALAR=1 ;;
    -h|--help) sed -n '2,9p' "$0"; exit 0 ;;
    *) PROYECTO="$arg" ;;
  esac
done

if [ "$ACTUALIZAR" -eq 1 ]; then
  echo "Descargando la última versión..."
  git -C "$RAIZ" pull --ff-only || { echo "No se pudo actualizar. Revisa si tienes cambios locales en $RAIZ" >&2; exit 1; }
fi

[ -d "$ORIGEN" ] || { echo "No encuentro $ORIGEN" >&2; exit 1; }

CONFIG_GLOBAL="${XDG_CONFIG_HOME:-$HOME/.config}/opencode"
if [ "$GLOBAL" -eq 1 ]; then
  DESTINO="$CONFIG_GLOBAL"
else
  [ -d "$PROYECTO" ] || { echo "La carpeta del proyecto no existe: $PROYECTO" >&2; exit 1; }
  DESTINO="$(cd "$PROYECTO" && pwd)/.opencode"
fi

SKILLS="cavernicola contexto-por-capas fragmentacion examen-proyecto"

quitar_mod() {
  rm -f "$DESTINO"/agents/spice*.md "$DESTINO"/commands/sp-*.md "$DESTINO/themes/spicenode.json"
  for s in $SKILLS; do rm -rf "$DESTINO/skills/$s"; done
  rm -rf "$DESTINO/plugins/spicenode"
}

if [ "$DESINSTALAR" -eq 1 ]; then
  quitar_mod
  echo "SPICENODE desinstalado de $DESTINO"
  echo "Si activaste el tema, cambia de tema con /themes en OpenCode."
  exit 0
fi

quitar_mod
mkdir -p "$DESTINO/agents" "$DESTINO/commands" "$DESTINO/skills" "$DESTINO/themes" "$DESTINO/plugins"
cp "$ORIGEN"/agents/spice*.md "$DESTINO/agents/"
cp "$ORIGEN"/commands/sp-*.md "$DESTINO/commands/"
for s in $SKILLS; do cp -R "$ORIGEN/skills/$s" "$DESTINO/skills/"; done
cp "$ORIGEN/themes/spicenode.json" "$DESTINO/themes/"
cp -R "$ORIGEN/plugins/spicenode" "$DESTINO/plugins/"

MENSAJE_TEMA="Tema: actívalo en OpenCode con /themes -> spicenode"
if [ "$TEMA" -eq 1 ]; then
  CLI="$CONFIG_GLOBAL/cli.json"
  mkdir -p "$CONFIG_GLOBAL"
  if [ ! -f "$CLI" ]; then
    printf '{\n  "theme": { "name": "spicenode", "mode": "dark" }\n}\n' > "$CLI"
    MENSAJE_TEMA="Tema: spicenode activado en $CLI"
  else
    MENSAJE_TEMA="Ya tienes $CLI: añade  \"theme\": { \"name\": \"spicenode\", \"mode\": \"dark\" }  o usa /themes"
  fi
fi

AG=$(ls "$DESTINO"/agents/spice*.md | wc -l | tr -d ' ')
CO=$(ls "$DESTINO"/commands/sp-*.md | wc -l | tr -d ' ')
echo ""
echo "  SPICENODE instalado en $DESTINO"
echo "  $AG agentes | $CO comandos | 4 skills | tema | plugin de interfaz"
echo "  $MENSAJE_TEMA"
echo ""
echo "  Siguiente paso: abre OpenCode en tu proyecto y escribe  /sp-inicio"
echo ""
