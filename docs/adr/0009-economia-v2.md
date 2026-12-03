# ADR 0009 · Economía v2: monedas semanales, cierre semanal de diamantes y logros solo con XP

- **Estado:** aceptado
- **Fecha:** 2026-12-03
- **Fase:** 7 (corrección de la economía de la Fase 6; sustituye partes del ADR 0007)

## Contexto

La primera prueba real de la economía (ADR 0007) sacó a la luz tres problemas:

- Las monedas no bajaban al entrar en un reto de Liga, porque se pagaba con un bonus reservado que
  no se veía como saldo.
- Los diamantes se pagaban al validar. La clasificación de la semana todavía puede cambiar, y un
  diamante ya gastado no se puede recuperar si el jugador baja de puesto después.
- Los logros daban diamantes, y subir varios niveles de golpe solo mostraba el último.

Además, el usuario fijó la dirección de negocio:

- En el futuro, las monedas se podrán comprar.
- Los diamantes se canjearán por recompensas reales.
- La motivación del jugador es farmear diamantes con retos (y para eso necesita monedas), sin
  regalar monedas ni diamantes y sin que deje de ser jugable gratis.

Decisiones del usuario del 2026-12-03:

- Monedas: 450 cada semana, siempre; 50 de actividad; 500 de bienvenida; nada más.
- La semana se cierra el lunes + 24 h.
- En Libre: cierre semanal con tope.
- Invitar a un grupo: aviso con «Unirme».

## Decisiones

### 1. Monedas semanales en el saldo normal (R11)
- Cada semana de Liga suma **450 monedas** al saldo general: cubren las 3 entradas de Liga más
  caras (150 cada una). No hay bonus reservado. Lo que no se gasta se queda.
- **Recuperación:** se pagan todas las semanas desde la creación del perfil, también las que no
  entraste. La concesión es perezosa: `sync_weekly_coins` se ejecuta al leer el monedero o la
  disponibilidad y al crear una participación. Ancla: `wallets.weekly_coins_through`. Clave:
  `weekly_coins:{user}:{semana}`.
- La entrada de Liga, como la de Libre, se paga de las monedas (`league_entry`). Sin saldo, la
  Liga sale como no disponible con `insufficient_coins`.
- Se mantienen las 500 de bienvenida y las 50 de actividad (una por semana con algún intento
  validado).

### 2. Diamantes y XP por puesto al cerrar la semana (R15)
- La semana del lunes `L` se cierra el lunes siguiente a las 00:00 (Madrid) **+ 24 h**: margen
  para validar los intentos del domingo. Cada participación guarda su `settles_at`.
- Al validar solo se conceden la XP base (50), las monedas de actividad y el récord.
- `settle_week` reparte, con la clasificación final:
  - **Liga:** diamantes (`diamonds_min + (max − min) · puntos / 120`) y XP por puesto, según
    `ParticipationScore`.
  - **Libre:** diamantes por percentil frente a todos los resultados validados del reto, con un
    **tope semanal por persona** de 200 diamantes (`free_weekly_diamond_cap`, provisional).
- **Idempotente:** el cerrojo asesor 1005 y la fila `week_settlements` evitan pagar dos veces.
  Las semanas se cierran en orden con `app.scripts.settle_weeks`, que se programará como cron en
  la Fase 9.
- **Validaciones tardías:** si una validación llega después del cierre, solo **suma**. Nunca se
  quitan diamantes ya pagados.
- La migración 0010 marca como ya cerradas las recompensas concedidas con la v1, que no se
  vuelven a pagar.

### 3. Logros solo con XP (R25)
- «Primer podio» y «Ganador de temporada» dejan de dar diamantes.
- Los diamantes solo nacen del rendimiento validado en el cierre semanal (`league_diamonds`,
  `free_diamonds`).

### 4. Una celebración por subida de nivel
- La celebración `level_up` lleva `from_level`, `level` y `xp_gained`.
- Si hay una sin ver, se amplía en lugar de crear otra.
- El móvil anima el salto entero (del 1 al 3) con «+N XP». Con «reducir movimiento» muestra
  directamente el nivel final.

### 5. Social (misma corrección)
- `GET /friends/{id}` también funciona para quien te ha enviado una solicitud pendiente
  (`relationship: incoming_request`).
- `POST /groups/{id}/invites`: cualquier miembro avisa a amigos que aún no son miembros (aviso
  `group_invite` → `/join/{código}`).
  - No se crean tablas nuevas.
  - Un aviso por persona y código.

## Anti-pay-to-win y riesgos

- **Liga:** pagar no da ventaja. Las 450 semanales cubren siempre los 3 retos, y comprar monedas
  no da más huecos ni más intentos (R2, R7).
- **Libre:** comprar monedas permite jugar más Libres y, por tanto, más diamantes. El tope
  semanal limita cuánto se puede convertir así; hay que ajustarlo con datos reales.
- ⚠️ **Riesgo legal (#18):** con monedas que se compran con dinero, retos que dan diamantes y
  diamantes canjeables por premios reales, el sistema puede tratarse como juego con dinero real.
  Normas afectadas:
  - Ley 13/2011 de regulación del juego;
  - guía 5.3 de Apple;
  - políticas de Google Play.

  Necesita revisión legal **antes** de la Fase 8 (compras) y de cualquier canje real.
- **Acumulación:** con la recuperación, una cuenta inactiva acumula 450 monedas por semana. Es
  intencionado (no castiga volver), pero, junto con el canje, puede incentivar granjas de
  cuentas. Revisar con la Fase 8: tope de recuperación o antigüedad mínima.
- **Cron:** sin `settle_weeks` programado no se paga ningún diamante. En local se lanza a mano.

## Alternativas descartadas

- **Pagar al validar y ajustar después:** permite gastar diamantes que luego habría que quitar.
- **Bonus reservado (v1):** confunde (el saldo no baja) y bloquea monedas que no sirven para
  nada más.
- **Cerrar la semana justo el lunes a las 00:00:** se pierden las validaciones del domingo por
  la noche.

## Consecuencias

- **Contratos:**
  - `WalletResponse` sustituye `league_bonus_*` por `weekly_coins`, `league_week_start` y
    `weekly_coins_next_at`.
  - `ChallengeAvailability` pierde `league_bonus_remaining`.
  - `ParticipationResponse` añade `rewards_settle_at` y `rewards_settled`.
  - `AchievementResponse` pierde `reward_diamonds`.
  - No hay apps publicadas, así que el cambio se acepta sin versionar. El móvil se actualiza en
    el mismo bloque.
- **Histórico:** los asientos `coins_league_bonus` siguen en el libro como historia.
