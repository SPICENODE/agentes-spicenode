---
name: fragmentacion
description: Partir el trabajo en fragmentos que caben en el presupuesto de tokens y dejar el relevo escrito antes de agotarlo. Úsala al planificar una tarea y cuando el presupuesto baje.
---

# Fragmentación del trabajo

Con planes gratuitos o limitados, el límite llega siempre. El objetivo es que nunca
llegue a mitad de un cambio: cada sesión termina en un estado que otra persona,
otra herramienta u otra sesión puede retomar.

## 1. Estimar antes de empezar

- Si la herramienta muestra el uso de contexto o de límite, úsalo.
- Si el usuario te dice cuánto le queda, úsalo.
- Si no hay dato, estima por tamaño: archivos a tocar, pruebas a escribir, número de
  módulos. Una tarea que toca más de un módulo o más de ~5 archivos es candidata a
  partirse.
- Si no cabe, propón **primera entrega** (lo mínimo verificable) y **segunda entrega**.

## 2. Zonas de presupuesto

| Queda       | Zona       | Qué haces                                                   |
| ----------- | ---------- | ----------------------------------------------------------- |
| > 50 %      | Construir  | Implementa el fragmento planificado.                        |
| 25 – 50 %   | Cerrar     | No abres nada nuevo. Terminas, pruebas y propones commit.   |
| < 25 %      | Relevo     | Paras y ejecutas el relevo (abajo).                         |

Avisa al usuario en una línea cada vez que cambies de zona.

## 3. Relevo

1. Estado coherente: commit si compila y pasa pruebas; si no, rama de respaldo
   `respaldo/<tarea>`. Nunca dejes rota la rama de integración.
2. Escribe `docs/RELEVO.md` con esta plantilla:

```
# Relevo · <fecha> · <tarea>

Rama: <rama> · Último commit: <hash>
Hecho:
- <...>
Falta:
- <...>
Archivos tocados: <rutas>
Para verificar: <comandos>
Siguiente paso exacto: <una acción concreta>
Contexto que cargar: <AGENTS.md, prompts/…, docs/…>
```

3. Entrada en `docs/AI_LOG.md` (via el subagente `spice-cronista`).
4. La siguiente sesión arranca con `$sp-retomar`.
