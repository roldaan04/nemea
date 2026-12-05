# Feature `guide` · «Cómo funciona» y guía de primera entrada

- **`/guide`** (`GuideScreen`): explicación completa de la app, accesible siempre desde Perfil
  («Cómo funciona NEMEA») y desde enlaces contextuales (`/guide?section=league` desde la hoja de
  confirmar Liga). Secciones: qué es, Liga y huecos, intentos y validación, puntos/ranking/
  temporadas, XP y niveles, logros, monedas, diamantes, gratis y Premium, amigos y grupos.
- **Cifras reales:** `content.ts` (`guideSections`) es una función pura que construye los textos
  con `GET /rules`. No hay números de negocio escritos a mano. Los logros vienen de
  `/me/achievements`.
- **Diamantes:** se explica que se ganan rindiendo y que la tienda llegará pronto. Nunca se
  prometen premios reales (decisiones-pendientes #18).
- **Primera entrada** (`FirstRunGuide` en Inicio): tres pasos y el CTA «Elige tu primer reto de
  Liga» → `/challenges?tab=league`, con «Ver la guía completa» y «Saltar». Se muestra mientras el
  usuario no ha jugado (sin XP y sin huecos de Liga usados esta semana, según la API) y no la ha
  cerrado en este dispositivo (`firstRun.ts`, marca en SecureStore; sin migración).
