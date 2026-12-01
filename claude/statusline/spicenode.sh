#!/usr/bin/env sh
# Barra de estado SPICENODE para Claude Code.
# Muestra la marca, el contexto usado y si hay un relevo pendiente o falta /sp-inicio.
entrada=$(cat)
dir=$(printf '%s' "$entrada" | sed -n 's/.*"current_dir"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' | head -n 1)
[ -n "$dir" ] || dir=$(pwd)
uso=$(printf '%s' "$entrada" | sed -n 's/.*"used_percentage"[[:space:]]*:[[:space:]]*\([0-9.]*\).*/\1/p' | head -n 1)

rojo=$(printf '\033[38;2;229;57;79m')
gris=$(printf '\033[38;2;166;158;155m')
ambar=$(printf '\033[38;2;240;176;58m')
fin=$(printf '\033[0m')

linea="${rojo}◆ SPICENODE${fin}"
if [ -n "$uso" ]; then
  entero=${uso%.*}
  color=$gris
  [ "$entero" -ge 50 ] 2>/dev/null && color=$ambar
  [ "$entero" -ge 75 ] 2>/dev/null && color=$rojo
  linea="$linea ${gris}·${fin} ${color}contexto ${entero}%${fin}"
fi
if [ -f "$dir/docs/RELEVO.md" ] && ! grep -qi "sin relevo pendiente" "$dir/docs/RELEVO.md"; then
  linea="$linea ${gris}·${fin} ${ambar}relevo pendiente${fin}"
elif [ -z "$( [ -f "$dir/AGENTS.md" ] && awk '/<!-- spicenode:inicio -->/{f=1} !f && NF{print} /<!-- spicenode:fin -->/{f=0}' "$dir/AGENTS.md")" ]; then
  linea="$linea ${gris}·${fin} ${rojo}/sp-inicio${fin}"
fi
printf '%s\n' "$linea"
