# <NOMBRE DEL PROYECTO>

<Una frase: qué hace y para quién.>

Este archivo se carga en todas las sesiones: mantenlo corto. El detalle está en
`docs/` y se lee solo cuando la tarea lo pide.

## Documentos

- Informe de requisitos aprobado: `docs/INFORME.md`
- Contexto y alcance: `docs/CONTEXT.md`
- Arquitectura y estructura: `docs/ARCHITECTURE.md`
- Flujo de Git: `docs/GIT_WORKFLOW.md`
- Historias (SP-xx): `docs/BACKLOG.md`
- Especificaciones por historia (SDD): `docs/specs/SP-xx.md` (`/sp-spec`)
- Decisiones cerradas: `docs/decisiones/ADR-*.md`
- Prompts de trabajo: `prompts/00-contexto.md` + prompt del módulo
- Registro de sesiones: `docs/AI_LOG.md` · Relevo pendiente: `docs/RELEVO.md`

## Reglas

- Una tarea por sesión, identificada por su ID `SP-xx`.
- SDD: no se programa sin informe y especificación aprobados por una persona.
- No cambies el alcance ni un ADR sin preguntar.
- <Estructura: dónde va cada cosa, 3–5 líneas.>
- <Límites numéricos clave.>
- <Lo que el sistema nunca debe hacer.>
- No inventes resultados: lo no ejecutado se marca como pendiente.

## Verificación obligatoria

```
<comando de formato>
<comando de lint/tipos>
<comando de pruebas>
<comando de build>
```

## Stack

<Frontend · Backend · BD · Despliegue>
