# Pantallas NEMEA · contenido y estados

Rutas Expo Router orientativas entre paréntesis. Navegación inferior: Inicio · Retos · Ranking · Amigos · Perfil.

## 0. Splash / Onboarding / Auth (`(auth)/`)
- Splash: el nativo muestra el isotipo sobre `bg`; después, splash animado en JS (isotipo → wordmark → slogan, con «Supéralo.» en `primary`). Con «reducir movimiento», sin animación.
- Onboarding (3 pasos): 1) Retos reales medibles; tus retos de Liga semanales cuentan para el ranking (sin cifras: el número de huecos lo decide el backend). 2) Compite en rankings mensuales y con amigos. 3) Pagar no te sube en el ranking (juego limpio). «Saltar» va al último paso, con «Crear cuenta» (primario) y «Ya tengo cuenta».
- Registro (`(auth)/sign-up`): email, contraseña (≥ 10 con letras y números), fecha de nacimiento DD/MM/AAAA (privada; menores de 14 bloqueados antes de crear la cuenta), casilla obligatoria no premarcada de Términos y Privacidad (enlaces en modal) y casilla opcional de comunicaciones. Tras enviar, mensaje genérico (no revela si el email existe).
- Verificación (`(auth)/verify-email`): código de 6 dígitos y reenvío con espera visible. Recuperación: email → código → contraseña nueva. Enlace de respaldo `nemea://auth/callback`.
- Login (`(auth)/sign-in`): error único «Email o contraseña incorrectos».
- Crea tu perfil (`(setup)/create-profile`): username con disponibilidad en vivo y nombre visible; vuelve a pedir fecha y términos si se perdieron los datos del registro.

## 1. Inicio (`(tabs)/index`)
- Cabecera: avatar, «¡Hola, {nombre}!», «Nivel 12», BalancePill (monedas, diamantes).
- Carrusel "Reto destacado" (ChallengeHero) con paginador de puntos.
- "Tus retos de Liga" + contador `2/3` → 3 LeagueSlotCard (ocupados/libre). Indicar cuándo se reinicia la semana.
- "Retos recomendados" + "Ver todos ›" → ChallengeCards.
- Estados: primera vez (sin retos jugados → CTA "Haz tu primer reto"), sin conexión, carga.
- Fase 2: solo saludo, destacados y recomendados (`GET /challenges/highlights`). Nivel, saldos y Liga se ocultan hasta que la API los tenga (nunca datos inventados). Catálogo vacío → «Los retos están en camino».

## 2. Catálogo de retos (`(tabs)/challenges`)
- Título "Retos", SegmentedTabs: Todos / Liga / Libres / Mis retos. «Liga» filtra los retos con `league_eligible = true`; «Libres», los «Solo libre» (`league_eligible = false`).
- Chip de modalidad en cada tarjeta: «Liga» si el reto es elegible para Liga; «Solo libre» si no (decisiones-pendientes #22).
- Lista de ChallengeCards (disciplina, dificultad, intentos, coste, recompensa).
- Filtros futuros: disciplina, dificultad, equipo necesario.
- Vacío en "Mis retos": «Aún no has hecho ningún reto. Elige uno y empieza a medir.» (con «Ver todos los retos»). `?tab=mine` abre «Mis retos» (desde Perfil).
- Tarjeta de «Mis retos» (ADR 0011): reto + chip, mejor marca validada en `h2` (o «Sin marca validada»), «2.º de 5 · +110 pts» en `ranking` si es Liga puntuada y «En marcha · te quedan N intentos · N por validar».
- Lista paginada (scroll infinito, tira para actualizar). Estados: carga (esqueletos), error con «Reintentar», vacío propio de cada pestaña, «cargando más» y error al cargar más (con cursor inválido, el listado se reinicia).

## 3. Detalle del reto (`challenges/[id]`)
- Hero a sangre con back y favorito. Chip de modo, título `h1`, descripción.
- 3 StatTiles: Intentos · Monedas (coste) · Diamantes (rango de recompensa).
- Tabs: Descripción · Ranking del reto · Técnica.
- Descripción: filas con icono — Formato, Tiempo, Reglas, Validación.
- Récord personal si existe.
- Fase 2: pestañas Descripción · Técnica (sin «Ranking del reto» ni favorito hasta tener datos). Descripción: Formato, Tiempo (si lo hay), Qué cuenta, Cuándo termina el intento, Reglas, Validación y **Seguridad** (visible sin buscarla). Técnica: Calentamiento y Técnica. Línea «disciplina · dificultad» y explicación de la modalidad (Liga o solo libre). «Comenzar reto» desactivado con «Muy pronto podrás jugarlo.»
- CTA fijo abajo: «Comenzar reto» → si quedan huecos de Liga, abre ConfirmLeagueSheet (Liga o Libre).
- Bloqueos visibles y explicados: sin monedas, sin huecos de Liga esta semana, reto ya usado como Liga.

## 4. Ejecución (`participations/[id]/record`)
- Implementado en la Fase 4: pantalla completa con «Intento N/M» y X (antes de grabar: «¿Salir sin grabar?», no gasta el intento, con aviso «Hasta que pulses «Grabar» puedes salir sin gastar el intento»; después: «¿Abandonar el intento?», cuenta como gastado). Permiso de cámara explicado («No se graba audio»). Cámara con «Grabar» / «Parar», cambio de cámara y cronómetro (máximo = tiempo fijo del reto + 10 s, o 10 min). Una grabación por intento; después, «¿Cuál ha sido tu resultado?» (repeticiones o segundos con coma), «Enviar a validar» con progreso de subida y «Reintentar envío» si falla.
- La pantalla de participación (`participations/[id]`) muestra cada intento con «Pendiente de validar», «Validado · valor» o «Rechazado: motivo», el «Mejor validado» y «Empezar intento N/M» o «Continuar intento». Recompensas: XP ganada y diamantes; hasta el cierre semanal, diamantes «—» y «Los diamantes (y la XP por puesto) se reparten al cerrar la semana, el martes…» (ADR 0009).
- Diseño original de referencia:
- Interfaz mínima, fondo cámara/foto oscurecida. Cerrar (X) con confirmación. "Intento 1/2".
- Objetivo en `h2` centrado, ProgressRing con contador, StatTiles inferiores: Tiempo · Racha actual · Mejor racha.
- Flujo de vídeo: grabación desde cámara → revisión → subir (barra de progreso, reanudable) → "Pendiente de validación".
- Entre intentos (Free): anuncio corto antes de desbloquear el siguiente; Premium: sin anuncio. Mismo nº de intentos para todos.
- Feedback inmediato claro; celebración solo tras validación confirmada. Subir varios niveles es UNA celebración: contador `display` en `xp` del nivel inicial al final, paso a paso, con «+N XP» (con «reducir movimiento», el nivel final directamente).

## 5. Resultado / Pendiente (`attempts/[id]/result`)
- Estado: Pendiente · Validado · Rechazado (con motivo).
- Validado: puntuación, posición/percentil, puntos de ranking (si Liga), XP, diamantes, récord personal. ShareCard + «Retar a un amigo».

## 6. Ranking (`(tabs)/ranking`)
- SegmentedTabs: Mensual · Histórico · Amigos.
- Podium + lista RankRow; fila del usuario resaltada y sticky. Cabecera con temporada actual y días restantes.
- Vacío temporada recién empezada: «La temporada acaba de empezar. Tus 3 retos de Liga cuentan desde ya.»
- Fase 5 (implementado): Mensual · Histórico · Amigos (desde la Fase 7, ranking real del círculo; con solo tú, «Compite con los tuyos» + «Invitar amigos»; `?tab=friends` lo abre desde un aviso). Cabecera «Temporada Diciembre de 2026 · Quedan N días» o «Día de margen: se validan los últimos intentos». Podio (con empates, puesto real) + RankRow; si no estás en el top recibido (50), tu fila queda fija abajo. Vacío sin cifras de huecos: «Tus retos de Liga cuentan desde ya…» + «Ver retos». La participación de Liga muestra «Puntos de Liga» y «Vas 2.º de 5 en este reto esta semana…».
- **Por reto** (ADR 0011): cuarta pestaña. Pills horizontales con los retos de Liga, selector de semana (← «Esta semana» / «Semana del 30 de noviembre» →, siguiente desactivada en la actual) con «reto · N jugadores». Filas con la marca validada como cifra y «+pts» como detalle; tu fila fija abajo si no está en la lista. Vacío: «Nadie ha marcado todavía» / «Esa semana no puntuó nadie».
- **Mensual, bajo el podio** (ADR 0011): tarjeta «Tu temporada» (puesto `h1` «2.º de 5», puntos en `ranking`, «Te faltan 100 pts para alcanzar a X (1.º)» pulsable o «Vas primero. Que no te alcancen.», huecos de Liga con barras y «Jugar reto de Liga» secundario, o «El lunes tienes más»); «Líderes de la semana» (carrusel de tarjetas por reto: corona, líder o «Nadie aún», marca, «Tú: 2.º de 5» en `primary` con borde turquesa, o «N jugadores» / «¿Te estrenas tú?»; abre «Por reto»); luego «Clasificación». Con la temporada vacía, ambas van bajo el vacío.
- Cualquier fila, el podio y tu fila fija abren el perfil del jugador (`players/[username]`, pista «Abre su perfil»).

## 7. Amigos y grupos (`(tabs)/friends`)
- Lista de amigos, invitar (deep link), grupos privados, ranking del grupo, chat de grupo (fase posterior), actividad ("Jorge te ha superado por 8 puntos").
- Fase 7 (hecho): SegmentedTabs **Amigos · Grupos · Actividad** (`Actividad · N` con no leídos; la tab muestra distintivo «1…9, 9+» y lo anuncia «N sin leer»).
  - Amigos: tarjeta de invitación (compartir enlace, copiar código «ABCD-2345», nuevo código), «Añadir por nombre de usuario» (exacto, sin buscador), solicitudes («Te quieren de rival» / «Esperando respuesta»; tocar a quien te la envía abre su perfil con «Te ha pedido amistad» y Aceptar/Rechazar) y lista de amigos → perfil (`users/[id]`; ver «Perfil de jugador» abajo). Enlace a bloqueados (`blocks`).
  - Grupos: «Crear grupo» (x/3), lista y unirse con código. Grupo (`groups/[id]`): «N de 50 miembros», ranking Mensual/Histórico, invitación (código/enlace y «Invitar amigos»: hoja con casillas de amigos que no son miembros → aviso con «Unirme»), miembros (el creador expulsa, regenera código y borra; todos pueden salir). `join/[code]` muestra vista previa y «Unirme al grupo» («Grupo completo» desactivado).
  - Actividad: feed con icono por tipo (los no leídos con borde y punto, no solo color) y «Activar avisos» solo en builds con push. Abrir el feed marca todo como leído.
- **Perfil de jugador** (ADR 0011, `users/[id]` y `players/[username]`): avatar, nombre, @usuario, nota de relación («Compartís grupo», «Te ha pedido amistad. ¿Aceptas el reto?»); StatTiles Nivel · puntos del mes con «Mes · 4.º» · Histórico; «Puntos» (fila por reto: trofeo, semana · puesto, marca y «+pts»; abre el reto); «En juego esta semana» solo para su círculo; récords. Solo lectura salvo amigo (quitar, bloquear) o solicitud recibida (aceptar, rechazar, bloquear). «No encontramos a este jugador» si no existe o hay bloqueo. Desde el grupo, el ranking y los miembros abren el perfil.
- Pieza compartible (R29, desde la participación con resultado validado): tarjeta con wordmark, reto, cifra `display` tabular, nombre y eslogan; «Compartir imagen» y «Compartir texto con enlace».

## 8. Perfil (`(tabs)/profile`)
- Fase 1: avatar (iniciales), nombre visible, @username y email; «Editar perfil» (username una vez cada 30 días, nombre visible, comunicaciones); Términos y Privacidad; «Cerrar sesión»; «Eliminar cuenta» (botón destructivo, doble confirmación).
- Fase 6 (hecho): nivel + barra XP (`xp`), «Ver monedero», logros (grid; bloqueados en gris con candado y la palabra «bloqueado» para lectores) y récords personales.
- «Tus puntos del mes» (ADR 0011): StatBadges de puntos y «N.º del mes», desglose por reto (`ScoreBreakdown`) y «Ver mis retos».
- Fases posteriores: marco cosmético, título e historial de temporadas.

## 9. Monedero y tienda (`wallet`, `store`)
- Fase 6 (hecho, `/wallet`): saldos (monedas, diamantes, nivel), barra XP, «Monedas semanales +450» con la fecha de las próximas (economía v2, ADR 0009) y movimientos legibles paginados. Se abre desde los saldos de Inicio y desde Perfil.
- Celebraciones (modal global): récord, logro, nivel y fin de temporada, de una en una, con háptica `success` y fundido si «reducir movimiento».
- Tienda de monedas (IAP) y cosméticos. Tienda de diamantes → "Próximamente" (sin premios reales en fase 1).
- Premium: comparativa Free vs Premium dejando claro que no da ventaja competitiva.

## 10. Notificaciones
- Competitivas: superado, a X puntos del top 3, récord batido, temporada termina en 2 días, se reinician tus huecos de Liga.
- Fase 7 (hecho): solicitud de amistad, amistad aceptada, alta en tu grupo, invitación a un grupo, «te han superado» y «han batido tu récord», en el feed y por push. El resto de tipos y las preferencias, pendientes (#31).
