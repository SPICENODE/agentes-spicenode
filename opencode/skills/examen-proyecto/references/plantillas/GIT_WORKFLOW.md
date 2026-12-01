# Flujo de Git

## Ramas

- Trabajo: `feature/<issue>-<descripcion-en-kebab-case>` desde `<rama de integración>`.
- Integración: `<develop | main>`. Nadie hace push directo a ramas protegidas.
- Promoción: `<feature/* → develop → main>`.

## Commits

Conventional Commits: `tipo(ámbito): descripción`.
Tipos: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `ci`, `style`, `perf`.

## Pull requests

Cuerpo fijo:

```
## Cambio
<problema y comportamiento resultante>

## Validación
<comandos ejecutados y resultado>

## Riesgos o pendiente
<...>
```

Revisa una persona distinta del autor. CI en verde no sustituye la revisión.

## Prohibido

Force push, `reset --hard`, `clean -fd`, borrar ramas remotas, reescribir historia
publicada o saltarse hooks.
