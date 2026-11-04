# Pantallas NEMEA · contenido y estados

Rutas Expo Router orientativas entre paréntesis. Navegación inferior: Inicio · Retos · Ranking · Amigos · Perfil.

## 0. Splash / Onboarding / Auth (`(auth)/`)
- Splash: `bg`, isotipo Corona centrado, wordmark, slogan.
- Onboarding (3 pasos máx.): 1) Retos reales medibles, 3 de Liga a la semana. 2) Compite en rankings mensuales y con amigos. 3) Pagar no te sube en el ranking (mensaje de juego limpio).
- Login/registro con Supabase Auth (email + Apple/Google cuando proceda). Aceptación de términos y edad mínima (ver decisiones pendientes).

## 1. Inicio (`(tabs)/index`)
- Cabecera: avatar, «¡Hola, {nombre}!», «Nivel 12», BalancePill (monedas, diamantes).
- Carrusel "Reto destacado" (ChallengeHero) con paginador de puntos.
- "Tus retos de Liga" + contador `2/3` → 3 LeagueSlotCard (ocupados/libre). Indicar cuándo se reinicia la semana.
- "Retos recomendados" + "Ver todos ›" → ChallengeCards.
- Estados: primera vez (sin retos jugados → CTA "Haz tu primer reto"), sin conexión, carga.

## 2. Catálogo de retos (`(tabs)/challenges`)
- Título "Retos", SegmentedTabs: Todos / Liga / Libres / Mis retos.
- Lista de ChallengeCards (disciplina, dificultad, intentos, coste, recompensa).
- Filtros futuros: disciplina, dificultad, equipo necesario.
- Vacío en "Mis retos": «Aún no has hecho ningún reto. Elige uno y empieza a medir.»

## 3. Detalle del reto (`challenges/[id]`)
- Hero a sangre con back y favorito. Chip de modo, título `h1`, descripción.
- 3 StatTiles: Intentos · Monedas (coste) · Diamantes (rango de recompensa).
- Tabs: Descripción · Ranking del reto · Técnica.
- Descripción: filas con icono — Formato, Tiempo, Reglas, Validación.
- Récord personal si existe.
- CTA fijo abajo: «Comenzar reto» → si quedan huecos de Liga, abre ConfirmLeagueSheet (Liga o Libre).
- Bloqueos visibles y explicados: sin monedas, sin huecos de Liga esta semana, reto ya usado como Liga.

## 4. Ejecución (`attempts/[id]/run`)
- Interfaz mínima, fondo cámara/foto oscurecida. Cerrar (X) con confirmación. "Intento 1/2".
- Objetivo en `h2` centrado, ProgressRing con contador, StatTiles inferiores: Tiempo · Racha actual · Mejor racha.
- Flujo de vídeo: grabación desde cámara → revisión → subir (barra de progreso, reanudable) → "Pendiente de validación".
- Entre intentos (Free): anuncio corto antes de desbloquear el siguiente; Premium: sin anuncio. Mismo nº de intentos para todos.
- Feedback inmediato claro; celebración solo tras validación confirmada.

## 5. Resultado / Pendiente (`attempts/[id]/result`)
- Estado: Pendiente · Validado · Rechazado (con motivo).
- Validado: puntuación, posición/percentil, puntos de ranking (si Liga), XP, diamantes, récord personal. ShareCard + «Retar a un amigo».

## 6. Ranking (`(tabs)/ranking`)
- SegmentedTabs: Mensual · Histórico · Amigos.
- Podium + lista RankRow; fila del usuario resaltada y sticky. Cabecera con temporada actual y días restantes.
- Vacío temporada recién empezada: «La temporada acaba de empezar. Tus 3 retos de Liga cuentan desde ya.»

## 7. Amigos y grupos (`(tabs)/friends`)
- Lista de amigos, invitar (deep link), grupos privados, ranking del grupo, chat de grupo (fase posterior), actividad ("Jorge te ha superado por 8 puntos").

## 8. Perfil (`(tabs)/profile`)
- Avatar con marco cosmético, nombre, título, nivel + barra XP (`xp`), logros (grid de insignias, bloqueadas en gris con candado), récords personales, historial de temporadas, ajustes.

## 9. Monedero y tienda (`wallet`, `store`)
- Saldos, movimientos (ledger legible), bonificación semanal de Liga.
- Tienda de monedas (IAP) y cosméticos. Tienda de diamantes → "Próximamente" (sin premios reales en fase 1).
- Premium: comparativa Free vs Premium dejando claro que no da ventaja competitiva.

## 10. Notificaciones
- Competitivas: superado, a X puntos del top 3, récord batido, temporada termina en 2 días, se reinician tus huecos de Liga.
