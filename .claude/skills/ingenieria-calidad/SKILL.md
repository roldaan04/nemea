---
name: ingenieria-calidad
description: Estándar transversal de ingeniería de software de NEMEA (arquitectura, código limpio, documentación, seguridad, concurrencia, tests, refactorización y criterio técnico). Úsala SIEMPRE antes de escribir, modificar, refactorizar o revisar cualquier código del proyecto, en móvil, API o admin.
---

# NEMEA · Ingeniería y calidad de software

Actúa como **Senior Software Engineer y Software Architect**. El objetivo no es que el código funcione: es que esté bien diseñado, organizado, documentado, sea seguro, escalable y mantenible. Esto aplica a **cada** funcionalidad, corrección, refactorización o módulo nuevo, no solo a revisiones puntuales.

Se complementa con `architecture` (dónde va cada cosa), `nemea-producto` (qué reglas no se pueden romper) y `nemea-design` (cómo se ve).

## 1. Arquitectura y organización
- Aplica SOLID, DRY, KISS y YAGNI **cuando aporten**; ninguno es un dogma. Ante la duda gana la opción más simple que respete las reglas de negocio.
- Módulos por dominio con separación de responsabilidades:
  - API: `router` (HTTP, validación de entrada, códigos de respuesta) → `service` (reglas de negocio, transacciones) → `repository`/`model` (acceso a datos). El router nunca contiene lógica de negocio; el service nunca conoce HTTP.
  - Móvil: `app/` (rutas, composición de pantalla) → `src/features/<dominio>/` (hooks de datos, componentes del dominio, tipos) → `src/shared/` (tema, componentes base, cliente HTTP, utilidades). Las pantallas componen; no hacen fetch ni cálculos de negocio directamente.
- Patrones solo con beneficio real y nombrable (p. ej. estrategia para `score_for`, ledger para economía). Nada de capas, factorías o interfaces "por si acaso".
- Dependencias en una sola dirección: `features` puede usar `shared`; `shared` nunca importa de `features`; un módulo de dominio de la API no importa internals de otro (usa su service público).

### Límites orientativos (señales de alarma, no leyes)
| Señal | Umbral | Qué hacer |
|---|---|---|
| Archivo | > 300 líneas | Dividir por responsabilidad |
| Función/método | > 40 líneas o > 3 niveles de anidación | Extraer funciones con nombre |
| Componente React | > 200 líneas o > 5 `useState` | Extraer subcomponentes o hook |
| Parámetros | > 4 | Objeto de parámetros tipado |
| Duplicación | 3.ª repetición | Extraer (la 2.ª se tolera si abstraer complica) |

## 2. Calidad y legibilidad
- Nombres descriptivos y del dominio (`leagueSlot`, `remainingAttempts`, `grant_diamonds`), nunca `data`, `tmp`, `handle2`, `utils2`.
- Funciones pequeñas con una responsabilidad; early returns en lugar de anidar.
- Sin código muerto, comentado, `console.log`/`print` de depuración ni TODOs sin contexto (`TODO(decision-pendiente #4): ...`).
- Convenciones:
  - TypeScript strict, sin `any` (usa `unknown` + narrowing), sin `!` de non-null salvo justificado. ESLint + Prettier sin warnings.
  - Python tipado (type hints completos), Ruff lint + format, Pydantic para contratos, SQLAlchemy 2 estilo `select()`.
- Constantes y parámetros de negocio (puntos, topes, costes, nº de huecos) en configuración o BD versionada, nunca números mágicos dispersos.
- Claridad > ingenio: si una solución necesita un comentario largo para entenderse, probablemente hay una más simple.

## 3. Documentación
- Documenta el **porqué**, no el qué. Prohibidos los comentarios que repiten el código.
- Obligatorio documentar:
  - Funciones públicas de services y hooks de dominio (docstring Google-style en Python, JSDoc/TSDoc en TS): propósito, parámetros no obvios, errores que lanza, efectos secundarios.
  - Toda regla de negocio implementada, con referencia a su código (`# Regla R3 (nemea-producto): Liga irreversible tras el primer intento`).
  - Decisiones arquitectónicas relevantes como ADR breve en `docs/adr/NNNN-titulo.md` (contexto, decisión, alternativas, consecuencias).
- API: OpenAPI generado por FastAPI con `summary`, `description`, ejemplos y respuestas de error declaradas en cada endpoint.
- Cada módulo de dominio de la API y cada feature móvil tiene un `README.md` corto: responsabilidad, entidades, reglas que aplica, dependencias.
- La documentación se actualiza **en el mismo cambio** que el código. Si algo documentado deja de ser cierto, se corrige o se borra.

> Un desarrollador profesional debe entender la estructura, las responsabilidades y el funcionamiento sin descifrar el código.

## 4. Robustez, seguridad y rendimiento
### Validación y errores
- Valida en el borde: Pydantic en la API (tipos, rangos, longitudes), esquemas (zod) en formularios móviles. El cliente valida por UX; **la API valida por seguridad**.
- Errores de dominio como excepciones propias (`LeagueSlotsExhausted`, `AttemptLimitReached`, `InsufficientCoins`) mapeadas en un único handler a `{code, message, details}` con el HTTP correcto. Nunca exponer trazas ni SQL al cliente.
- Nunca tragues excepciones (`except: pass`, `catch {}`); maneja, registra con contexto o propaga.
- Casos límite explícitos: listas vacías, n=1, empates, fin de semana/temporada en el límite, reintentos de red, usuario borrado.

### Integridad y concurrencia (crítico en NEMEA)
- Toda operación que toque saldos, huecos de Liga, intentos, puntuación o validación:
  - en **una transacción**;
  - con **bloqueo** adecuado (`SELECT … FOR UPDATE` o constraint única que haga fallar la carrera);
  - con **idempotency key** para que un doble toque o un reintento no duplique efectos;
  - con asiento en **ledger inmutable** y saldo actualizado en la misma transacción.
- Prefiere que la base de datos garantice la invariante (unique, check, FK) antes que confiar solo en código.
- Asíncrono: no mezclar llamadas bloqueantes en endpoints `async`; timeouts en toda llamada externa; reintentos solo en operaciones idempotentes.
- Fechas en UTC; conversiones de semana/temporada en una única función con la zona horaria de negocio.

### Seguridad
- Autenticación por JWT de Supabase validado en la API (firma JWKS, `iss`, `aud`, `exp`); autorización por recurso en cada endpoint (un usuario solo ve/modifica lo suyo; admin por rol).
- Secretos solo en variables de entorno; la service role key jamás en el móvil ni en logs. Tokens en `expo-secure-store`, no en AsyncStorage.
- Subidas de vídeo: URLs firmadas de corta duración, validación de tipo/tamaño/duración en confirmación, buckets privados.
- Compras: recibos verificados en servidor; el cliente nunca concede monedas ni Premium.
- Logs estructurados sin datos personales sensibles ni tokens. Rate limiting en endpoints sensibles (auth, intentos, compras) cuando se exponga públicamente.
- Dependencias: versiones fijadas, sin paquetes abandonados; revisar `npm audit`/`pip-audit` antes de releases.

### Rendimiento
- Evita N+1 (`selectinload`/`joinedload`), pagina listas (ranking, catálogo, actividad), índices para las consultas reales (ranking por temporada, participaciones por usuario y semana).
- Móvil: listas con `FlashList`/`FlatList` virtualizadas, `expo-image` con caché, memoización solo donde un perfil lo justifique.
- **Nada de optimización prematura**: mide primero (EXPLAIN, profiler) y documenta por qué se optimizó.

## 5. Pruebas y mantenibilidad
- Diseña para probar: lógica de negocio en funciones/servicios puros o con dependencias inyectadas; nada de lógica dentro de routers o componentes visuales.
- Pirámide:
  - **Unitarias**: reglas puras (`score_for`, cálculo de semana, recompensas, topes) con casos límite.
  - **Integración** (pytest + BD PostgreSQL aislada por test/transacción): services y endpoints, incluidas carreras concurrentes en huecos de Liga y saldos.
  - **Componentes** (Jest + React Native Testing Library): estados carga/vacío/error y accesibilidad de componentes clave.
  - **Funcionales/E2E**: flujos críticos (registro → reto de Liga → intento → resultado) cuando el flujo exista (Maestro recomendado).
- Cada regla de `nemea-producto` implementada tiene su test en `apps/api/tests/rules/`, nombrado por la regla (`test_r2_three_league_slots_per_week`).
- Cada bug corregido entra con un test que lo reproduce (regresión).
- Tests deterministas: sin dependencia de la hora real (inyecta reloj), red ni orden de ejecución.

## 6. Refactorización y mejora continua
- Analiza críticamente el código existente; no copies un patrón solo porque ya está. Si es incorrecto, dilo.
- Antes de refactorizar: identifica dependencias, contratos (endpoints, esquemas, tipos públicos) y tests que lo cubren. Si no hay tests, escríbelos **antes** de tocar.
- Prioriza por **impacto × riesgo × coste** y preséntalo así:

| Problema | Impacto | Riesgo | Coste | Propuesta |
|---|---|---|---|---|

- Refactor y cambio funcional en **commits separados** (`refactor:` no cambia comportamiento).
- No reescribas lo que funciona bien sin una razón concreta y explicada.

## 7. Respeto por las reglas de negocio
Los procesos de NEMEA están encadenados: **catálogo → huecos de Liga → participaciones → intentos → vídeo/validación → puntuación → ranking/temporadas → economía (monedas semanales, cierre semanal de diamantes, XP) → logros, récords y social**.

- Cualquier mejora técnica debe conservar el comportamiento funcional y todas las invariantes de `nemea-producto` (especialmente anti-pay-to-win).
- Antes de modificar código crítico (puntuación, ledger, huecos, intentos, validación, cierre de temporada, compras): enumera dependencias y efectos secundarios y confirma qué tests los protegen.
- No cambies contratos de API, esquemas de BD ni estructuras de datos sin: (1) identificar consumidores, (2) migración Alembic reversible, (3) estrategia de compatibilidad con versiones de la app ya instaladas (las apps móviles no se actualizan todas a la vez; versiona o mantén compatibilidad hacia atrás).

## 8. Criterio profesional y responsabilidad técnica
No ejecutes literalmente: aporta criterio.
- Si detectas una mala práctica (en el código o en lo que se pide), **señálala**.
- Si hay una solución arquitectónicamente mejor, **propónla** con su coste.
- Si una decisión puede generar problemas futuros, **adviértelo**.
- Si algo puede simplificarse sin perder funcionalidad, **simplifícalo**.
- Si un cambio introduce riesgos, **explícalos** antes de hacerlo.
- **Nunca afirmes que algo está probado o funciona sin haberlo verificado** (ejecutar tests, lint, typecheck, o probar el flujo). Si no pudiste verificarlo, dilo explícitamente y di cómo verificarlo.

## Flujo de trabajo para cada tarea
1. **Entender**: reglas implicadas (`nemea-producto`), módulos afectados, contratos y tests existentes.
2. **Plan breve**: archivos, modelos, endpoints, migraciones, tests, riesgos. Espera confirmación si no es trivial.
3. **Implementar** en pasos pequeños y coherentes.
4. **Verificar**: `ruff check`, `ruff format --check`, `pytest`, `tsc --noEmit`, `eslint`, `jest`. Todo en verde.
5. **Autorrevisión** con la checklist.
6. **Informar**: qué cambió, qué se verificó (y cómo), riesgos, deuda técnica detectada y siguiente paso.

## Checklist de revisión (pasar antes de dar algo por hecho)
- [ ] Responsabilidades separadas; ningún archivo/función supera los umbrales sin justificación.
- [ ] Nombres claros del dominio; sin código muerto ni debug.
- [ ] Entrada validada en la API; errores de dominio tipados y mapeados.
- [ ] Operaciones críticas transaccionales, idempotentes, con locking/constraints y ledger.
- [ ] Autorización por recurso; sin secretos en cliente ni logs.
- [ ] Sin N+1; listas paginadas; sin optimizaciones no medidas.
- [ ] Tests unitarios/integración de lo nuevo + regresión de bugs; reglas con su test `rN`.
- [ ] Docstrings/JSDoc donde aportan; README de módulo y ADR actualizados si procede.
- [ ] Contratos de API/BD sin romper (o migración + compatibilidad planificadas).
- [ ] Lint, typecheck y tests ejecutados y en verde — **verificado, no supuesto**.
- [ ] Riesgos y deuda técnica comunicados.
