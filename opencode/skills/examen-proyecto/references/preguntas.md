# Banco de preguntas del examen

Recorre los bloques en orden. No hace falta hacer todas las preguntas: salta las que
ya estén respondidas y profundiza donde haya dudas. Entre paréntesis, opciones típicas
para ofrecer en la herramienta de preguntas.

## Bloque 1 · Visión

1. En una frase, ¿qué hace la aplicación y para quién?
2. ¿Qué problema concreto resuelve? ¿Cómo se resuelve hoy sin ella?
3. ¿Es un proyecto de clase, un TFG/PI, un encargo real o personal?
4. ¿Cuál es la fecha de entrega y qué se evalúa? (demo, memoria, código, defensa)
5. Si solo pudieras enseñar una pantalla o flujo el día de la entrega, ¿cuál sería?

## Bloque 2 · Usuarios y casos de uso

1. ¿Qué tipos de usuario hay? (anónimo, registrado, administrador, otros)
2. Para cada tipo: ¿qué tres cosas necesita hacer sí o sí?
3. ¿Hace falta registro e inicio de sesión? (email + contraseña, Google/GitHub, sin cuentas)
4. ¿Cada usuario ve solo sus datos o hay datos compartidos?
5. ¿Desde dónde se usa? (escritorio, móvil, ambos) ¿Idiomas?

## Bloque 3 · Alcance

1. Lista las funcionalidades que imaginas. Después: ¿cuáles son imprescindibles para
   la entrega (MVP)?
2. ¿Qué queda explícitamente fuera de alcance para no perder tiempo?
3. ¿Qué sería «extra» si sobra tiempo?
4. ¿Hay algo que ya esté hecho y deba conservarse tal cual?

## Bloque 4 · Datos

1. ¿Qué información se guarda? Enumera las entidades (usuario, pedido, proyecto…).
2. Relaciones entre ellas (un usuario tiene muchos X…).
3. ¿Se suben archivos? Tipo, tamaño máximo y dónde se guardan.
4. ¿Hay datos personales o sensibles? (RGPD, contraseñas, pagos)
5. ¿Hace falta importar o exportar datos? (CSV, PDF, API externa)

## Bloque 5 · Tecnología

1. ¿Hay tecnologías obligatorias por la asignatura o el cliente?
   (Frontend: React, Angular, Vue, HTML/JS · Backend: Node/Nest/Express, Spring,
   Django/FastAPI, PHP/Laravel · BD: PostgreSQL, MySQL, MongoDB, SQLite)
2. ¿Qué domina el equipo y qué le apetece aprender?
3. ¿Monorepo o repositorios separados?
4. ¿Servicios externos? (correo, pagos, mapas, IA, almacenamiento)
5. ¿Dónde se despliega? (local, VPS, Render/Railway/Vercel, Docker, sin despliegue)

## Bloque 6 · Arquitectura y reglas

1. ¿Hay una arquitectura pedida? (MVC, capas, hexagonal, microservicios, libre)
2. ¿Prefijo y versionado de la API? (ej. `/api/v1`)
3. Convenciones de nombres e idioma del código (español/inglés).
4. Límites numéricos importantes (tamaño de archivo, tiempo de respuesta, nº de elementos).
5. ¿Qué no debe hacer nunca el sistema? (ej. ejecutar archivos subidos, guardar
   contraseñas en claro)

## Contrato (obligatorio si hay API o formularios)

1. Propón rutas, métodos y cuerpo de cada operación y pide confirmación.
2. ¿Qué código y mensaje devuelve cada error? (propón 422 validación, 404 no existe, 409 duplicado)
3. ¿Cómo se normaliza el texto? (recortar espacios, mayúsculas)
4. ¿Desde qué dispositivos se accede y por qué red? ¿Dónde se guardan los datos?

## Bloque 7 · Seguridad y calidad

1. Autenticación: ¿sesiones, JWT, cookies? ¿Roles?
2. ¿Pruebas obligatorias? (unitarias, integración, E2E) ¿Cobertura mínima?
3. Linter y formateador (ESLint/Prettier, Ruff/Black, Checkstyle…).
4. Accesibilidad y diseño responsive: ¿se evalúan?
5. ¿Qué comandos deben pasar siempre antes de entregar? (lint, test, build)

## Bloque 8 · Equipo y flujo de trabajo

1. ¿Cuántas personas y qué área lleva cada una?
2. ¿Usáis GitHub/GitLab? ¿Issues, Projects, PR con revisión?
3. Ramas: (solo `main` · `feature/*` → `main` · `feature/*` → `develop` → `main`)
4. ¿Quién revisa cada PR? ¿Se permite fusionar sin revisión?
5. ¿Sprints o entregas parciales? ¿Fechas?
6. ¿Qué herramientas de IA y qué plan tenéis? (gratuito, de pago, límites conocidos)

## Bloque 9 · Diseño

1. ¿Hay diseño previo (Figma, bocetos) o marca (colores, logo, tipografía)?
2. Estilo deseado en tres palabras.
3. Pantallas principales, en orden de importancia.

## Bloque 10 · Riesgos

1. ¿Qué es lo que más miedo da del proyecto?
2. ¿Qué parte nadie del equipo sabe hacer todavía?
3. ¿Qué pasa si no da tiempo? ¿Qué se recorta primero?
