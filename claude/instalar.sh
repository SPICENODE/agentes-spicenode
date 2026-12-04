#!/usr/bin/env sh
# Instala el mod SPICENODE para Claude Code: subagentes, comandos, skills, estilo de salida y barra de estado.
#
#   ./instalar.sh --global --ajustes      # para todos tus proyectos + barra de estado, estilo y bloqueos de Git
#   ./instalar.sh --global                # solo los archivos
#   ./instalar.sh ~/ruta/proyecto         # solo en un proyecto
#   ./instalar.sh --global --actualizar   # descarga la última versión y reinstala
#   ./instalar.sh --global --desinstalar  # quitarlo
set -eu

RAIZ="$(cd "$(dirname "$0")" && pwd)"
GLOBAL=0; AJUSTES=0; ACTUALIZAR=0; DESINSTALAR=0; PROYECTO="$(pwd)"
for arg in "$@"; do
  case "$arg" in
    --global) GLOBAL=1 ;;
    --ajustes) AJUSTES=1 ;;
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

if [ "$GLOBAL" -eq 1 ]; then
  DESTINO="$HOME/.claude"
else
  [ -d "$PROYECTO" ] || { echo "La carpeta del proyecto no existe: $PROYECTO" >&2; exit 1; }
  DESTINO="$(cd "$PROYECTO" && pwd)/.claude"
fi
SKILLS="cavernicola contexto-por-capas fragmentacion examen-proyecto"

quitar_mod() {
  rm -f "$DESTINO"/agents/spice-*.md "$DESTINO"/commands/sp-*.md "$DESTINO/output-styles/spicenode.md"
  for s in $SKILLS; do rm -rf "$DESTINO/skills/$s"; done
  rm -rf "$DESTINO/spicenode"
}

if [ "$DESINSTALAR" -eq 1 ]; then
  quitar_mod
  echo "SPICENODE desinstalado de $DESTINO"
  echo "Si usaste --ajustes, quita statusLine y outputStyle de settings.json."
  exit 0
fi

quitar_mod
mkdir -p "$DESTINO/agents" "$DESTINO/commands" "$DESTINO/skills" "$DESTINO/output-styles" "$DESTINO/spicenode"
cp "$RAIZ"/agents/spice-*.md "$DESTINO/agents/"
cp "$RAIZ"/commands/sp-*.md "$DESTINO/commands/"
for s in $SKILLS; do cp -R "$RAIZ/skills/$s" "$DESTINO/skills/"; done
cp "$RAIZ/output-styles/spicenode.md" "$DESTINO/output-styles/"
cp "$RAIZ"/statusline/* "$DESTINO/spicenode/"
chmod +x "$DESTINO/spicenode/spicenode.sh"

MENSAJE="Ajustes: añade --ajustes para la barra de estado, el estilo SPICENODE y el bloqueo de comandos Git peligrosos."
if [ "$AJUSTES" -eq 1 ]; then
  AJ="$DESTINO/settings.json"
  BLOQUE=$(cat <<EOF
{
  "permissions": {
    "deny": ["Bash(git push --force:*)", "Bash(git push -f:*)", "Bash(git reset --hard:*)", "Bash(git clean -f:*)"]
  },
  "statusLine": { "type": "command", "command": "sh $DESTINO/spicenode/spicenode.sh", "padding": 0 },
  "outputStyle": "SPICENODE"
}
EOF
)
  if [ ! -f "$AJ" ]; then
    printf '%s\n' "$BLOQUE" > "$AJ"
    MENSAJE="Ajustes creados en $AJ"
  else
    printf '%s\n' "$BLOQUE" > "$DESTINO/spicenode/ajustes-spicenode.json"
    MENSAJE="Ya tienes $AJ: copia en él lo que hay en $DESTINO/spicenode/ajustes-spicenode.json"
  fi
fi

echo ""
echo "  SPICENODE instalado en $DESTINO"
echo "  5 subagentes | 11 comandos | 4 skills | estilo SPICENODE | barra de estado"
echo "  $MENSAJE"
echo ""
echo "  Siguiente paso: abre Claude Code en tu proyecto y escribe  /sp-inicio"
echo ""
