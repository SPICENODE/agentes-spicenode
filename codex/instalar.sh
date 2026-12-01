#!/usr/bin/env sh
# Instala el mod SPICENODE para Codex: skills ($sp-...), subagentes y reglas del método en AGENTS.md.
#
#   ./instalar.sh --global                # para todos tus proyectos (recomendado)
#   ./instalar.sh ~/ruta/proyecto         # solo en un proyecto
#   ./instalar.sh --global --actualizar   # descarga la última versión y reinstala
#   ./instalar.sh --global --desinstalar  # quitarlo
set -eu

RAIZ="$(cd "$(dirname "$0")" && pwd)"
GLOBAL=0; ACTUALIZAR=0; DESINSTALAR=0; PROYECTO="$(pwd)"
for arg in "$@"; do
  case "$arg" in
    --global) GLOBAL=1 ;;
    --actualizar) ACTUALIZAR=1 ;;
    --desinstalar) DESINSTALAR=1 ;;
    -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
    *) PROYECTO="$arg" ;;
  esac
done

if [ "$ACTUALIZAR" -eq 1 ]; then
  echo "Descargando la última versión..."
  git -C "$RAIZ" pull --ff-only || { echo "No se pudo actualizar. Revisa si tienes cambios locales en $RAIZ" >&2; exit 1; }
fi

CODEX_DIR="${CODEX_HOME:-$HOME/.codex}"
if [ "$GLOBAL" -eq 1 ]; then
  SKILLS_DEST="$HOME/.agents/skills"
  AGENTES_DEST="$CODEX_DIR/agents"
  AGENTS_MD="$CODEX_DIR/AGENTS.md"
else
  [ -d "$PROYECTO" ] || { echo "La carpeta del proyecto no existe: $PROYECTO" >&2; exit 1; }
  P="$(cd "$PROYECTO" && pwd)"
  SKILLS_DEST="$P/.agents/skills"
  AGENTES_DEST="$P/.codex/agents"
  AGENTS_MD="$P/AGENTS.md"
fi

quitar_bloque() {
  [ -f "$AGENTS_MD" ] || return 0
  awk '/<!-- spicenode:inicio -->/{fuera=1} !fuera{print} /<!-- spicenode:fin -->/{fuera=0}' "$AGENTS_MD" > "$AGENTS_MD.tmp"
  # Quita líneas en blanco al final.
  awk 'NF{for(i=0;i<v;i++)print "";v=0;print;next}{v++}' "$AGENTS_MD.tmp" > "$AGENTS_MD"
  rm -f "$AGENTS_MD.tmp"
  # Si solo contenía el bloque del método, el archivo se queda vacío: se borra.
  grep -q '[^[:space:]]' "$AGENTS_MD" || rm -f "$AGENTS_MD"
}

quitar_mod() {
  for d in "$RAIZ"/skills/*/; do rm -rf "$SKILLS_DEST/$(basename "$d")"; done
  rm -f "$AGENTES_DEST"/spice-*.toml
  quitar_bloque
}

if [ "$DESINSTALAR" -eq 1 ]; then
  quitar_mod
  echo "SPICENODE desinstalado (skills, subagentes y bloque de $AGENTS_MD)"
  exit 0
fi

quitar_mod
mkdir -p "$SKILLS_DEST" "$AGENTES_DEST" "$(dirname "$AGENTS_MD")"
for d in "$RAIZ"/skills/*/; do cp -R "$d" "$SKILLS_DEST/$(basename "$d")"; done
cp "$RAIZ"/agents/spice-*.toml "$AGENTES_DEST/"
if [ -s "$AGENTS_MD" ]; then printf '\n' >> "$AGENTS_MD"; fi
cat "$RAIZ/AGENTS.spicenode.md" >> "$AGENTS_MD"

NS=$(ls -d "$RAIZ"/skills/*/ | wc -l | tr -d ' ')
NA=$(ls "$AGENTES_DEST"/spice-*.toml | wc -l | tr -d ' ')
echo ""
echo "  SPICENODE instalado para Codex"
echo "  $NS skills en $SKILLS_DEST"
echo "  $NA subagentes en $AGENTES_DEST"
echo "  Reglas del método en $AGENTS_MD"
echo ""
echo "  Siguiente paso: abre Codex en tu proyecto y escribe  \$sp-inicio"
echo ""
