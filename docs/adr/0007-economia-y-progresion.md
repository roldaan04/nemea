# ADR 0007 · Economía y progresión: libro, monederos, bonus de Liga, diamantes, XP y logros

- **Estado:** aceptado; sustituido en parte por el [ADR 0009](0009-economia-v2.md) (bonus de Liga, momento del pago de diamantes, logros con diamantes, celebración de nivel)
- **Fecha:** 2026-12-03
- **Fase:** 6 (economía y progresión)

## Contexto

La Fase 5 creó un libro inmutable solo para los puntos de ranking. La Fase 6 añade monedas,
bonus de Liga, diamantes, XP, niveles, logros, récords y celebraciones (R10–R17, R22–R25). El
usuario decidió el 2026-12-03 las dudas #7, #8, #9 y #10, y las cifras de monedas y logros.

## Decisiones

### 1. Un solo libro y monederos como proyección
- `ledger_entries` admite los activos `ranking_points`, `coins`, `coins_league_bonus`, `diamonds`
  y `xp`. `season_id` y `participation_id` pasan a ser opcionales (con checks: los puntos los
  exigen) y se añade `week_start` (obligatorio en el bonus de Liga). El trigger de inmutabilidad
  compara con `IS NOT DISTINCT FROM` para que los nulos no impidan anonimizar.
- `wallets` (monedas, diamantes, XP, bonus de la semana) es la proyección: se actualiza en la
  misma transacción, **solo con los asientos realmente insertados** (`INSERT … ON CONFLICT DO
  NOTHING RETURNING`). Un reintento o un doble toque no suma dos veces.
- El nivel no se guarda: se deriva de la XP (`100·n·(n−1)/2` XP para el nivel `n`).
- La migración 0008 crea el monedero de cada perfil existente con sus 500 monedas de bienvenida y
  su asiento (`welcome:{id}`).

### 2. Monedas (R10, R13) y bonus de Liga (R11, #7)
- 500 monedas al crear el perfil y 50 por cada semana de Liga en la que te validan al menos un
  intento (Liga o Libre), una vez por semana (`weekly_activity:{user}:{semana}`).
- **Bonus reservado:** cada semana hay 450 monedas de bonus aparte (cubren los 3 retos más caros).
  La entrada de Liga se cobra del bonus, nunca de las monedas generales. Lo que sobra caduca el
  lunes y no paga Libres. El bonus se concede con un asiento al entrar en el primer reto de Liga
  de la semana. Si un reto futuro costara más de lo que queda, se cobra solo lo que queda.
- Los Libres cuestan su `entry_cost_coins` de las monedas generales. Sin saldo: 409
  `insufficient_coins` (con `cost` y `balance`). Se comprueba **antes** de insertar la
  participación.

### 3. Diamantes (R14, R15, #8)
- Liga: `diamonds_min + round((diamonds_max − diamonds_min) · puntos / 120)`, con los puntos de la
  tabla R21. Se ajustan con asientos +/− con cada recálculo del grupo, hasta que se congela la
  temporada (como los puntos).
- Libre: el mismo cálculo con el puesto entre **todos** los resultados validados del reto.
  **Sin tope diario** (#8). Solo suben: una validación peor no quita lo ganado.
- Ningún endpoint concede diamantes: solo nacen de validaciones, logros y cierres.

### 4. XP y niveles (R22, R23, #9)
- 50 XP por participación con algún intento validado. Liga: +50/+35/+25 al podio, +15 al top 10 %
  y +5 al top 50 %, ajustable hasta congelar.
- Fin de temporada (al cerrarla): 1.º 1.000, top 3 500, top 10 % 300, top 50 % 150, el resto 50.
- Subir de nivel deja una celebración `level_up`.

### 5. Logros, récords y celebraciones (R24, R25, #10)
- Logros como datos (`achievements.py`): Primer reto (50 XP), 4 semanas seguidas con Liga
  validada (200 XP), Primer podio (100 XP + 25 💎), 500 toques (150 XP), 10 triples (150 XP),
  Primeros 100 diamantes (50 XP) y Ganador de temporada (500 XP + 100 💎). Se ganan una vez
  (PK `user_id + achievement_key`) y no se pierden. Se evalúan tras cada validación (hasta 3
  rondas, porque una recompensa puede desbloquear otro logro) y en el cierre de temporada.
- Récord personal = mejor resultado validado por reto, en Liga y Libre. Mejorarlo deja la
  celebración «Nuevo récord»; el primero no.
- `celebrations` guarda récords, logros, niveles y cierres hasta que el usuario los ve
  (`POST /me/celebrations/{id}/seen`, idempotente).

### 6. Concurrencia
- Se mantiene el orden de cerrojos de ADR 0006 (usuario → grupo; temporada aparte). Los
  monederos se actualizan **al final** de cada transacción y **en orden de `user_id`**
  (`Ledger.flush`): dos transacciones que tocan varios monederos (recálculo de grupo, cierre)
  nunca se esperan en ciclo. Test con cuatro validaciones simultáneas y cierres simultáneos.

### 7. API
- `GET /me/wallet`, `GET /me/wallet/movements` (cursor), `GET /me/achievements`,
  `GET /me/records`, `GET /me/celebrations` y `POST /me/celebrations/{id}/seen`.
- `ParticipationResponse` añade `xp_earned` y `diamonds_earned`; `ChallengeAvailability` añade
  `entry_cost_coins`, `coins` y `league_bonus_remaining`, y el motivo `insufficient_coins`. Todos
  con valor por defecto: las apps instaladas los ignoran.

## Alternativas descartadas
- **Cobrar la Liga de las monedas generales:** castiga jugar Liga y empuja a comprar (pay-to-win
  indirecto).
- **Tablas de libro separadas por activo:** duplican trigger, claves y anonimización sin ganar nada.
- **Tope diario de diamantes en Libres:** el usuario lo descartó (#8); el percentil ya limita el
  valor de repetir retos fáciles.

## Consecuencias
- Cambiar cifras es crear `ECONOMY_V2`; los asientos ya escritos no se reescriben.
- Los ajustes de Liga (diamantes, XP) pueden **restar**, como los puntos. Se ven en «Movimientos».
- Las compras de monedas (Fase 8) solo añadirán asientos `coins` tras verificar el recibo en el
  servidor. Nunca tocan puntos, diamantes ni XP (R12).
- Pendiente: en qué se gastan los diamantes (tienda cosmética, premios: #18).
