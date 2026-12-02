---
name: sp-relevo
description: "Cierra la sesión antes de quedarse sin tokens y deja el relevo escrito para continuar después. Solo cuando el usuario escriba $sp-relevo. Uso: $sp-relevo [motivo]"
---

Modo relevo. Motivo: lo que el usuario escriba después de `$sp-relevo`

Sigue la skill `fragmentacion`, apartado «Relevo»:

1. No empieces nada nuevo.
2. Deja el árbol en un estado coherente: si lo hecho compila y pasa pruebas, propón
   un commit; si no, propón una rama de respaldo. No rompas la rama de integración.
3. Escribe `docs/RELEVO.md` con la plantilla de la skill: qué está hecho, qué falta,
   archivos tocados, comandos para verificar y el siguiente paso exacto.
4. Pide a el subagente `spice-cronista` la entrada en `docs/AI_LOG.md`.
5. Responde solo con la ruta del relevo y el siguiente paso.
