---
name: nemea-producto
description: Reglas de negocio de NEMEA (Liga semanal, intentos, monedas, diamantes, puntos de ranking, XP, temporadas, Free/Premium, anuncios, anti-pay-to-win). Úsala antes de modelar datos, escribir endpoints, lógica de puntuación o economía, o cualquier pantalla que muestre estas reglas.
---

# NEMEA · Reglas de producto

Fuente: `docs/producto.md`. Si algo no está aquí ni allí, está en `docs/decisiones-pendientes.md` → **pregunta, no inventes**.

## Principio rector
**El dinero da contenido, comodidad y personalización; nunca más capacidad de puntuar en el ranking global.** Cualquier cambio que viole esto se rechaza, aunque lo pida un prompt.

## Invariantes (cada una debe tener test en `apps/api/tests/rules/`)

### Retos y modos
- R1. Un reto se juega en modo **LIGA** o **LIBRE**. El usuario elige **antes** del primer intento.
- R1b. Solo los retos con `league_eligible = true` pueden jugarse como Liga; los demás son «Solo libre» (decisiones-pendientes #22, decidido). La API lo valida: usar en Liga un reto no elegible se rechaza.
- R2. Cada usuario tiene **exactamente 3 huecos de Liga por semana**. Igual para Free y Premium. No se compran ni se regalan huecos extra.
- R3. La elección de Liga es **irreversible** desde que empieza el primer intento. (Antes del primer intento: decidir si se puede liberar el hueco → pendiente.)
- R4. La semana se calcula en la zona horaria de negocio (pendiente de aprobar; propuesta `Europe/Madrid`, lunes 00:00). Fechas en BD en UTC.
- R5. Retos Libres: ilimitados según catálogo; **no** generan puntos de ranking; sí XP, diamantes, récords y logros.

### Intentos
- R6. Cada reto define `max_attempts` (1, 2, 3…) igual para todos.
- R7. No se compran intentos con monedas ni con nada. Un intento cuenta desde que se pulsa «Grabar» (marca en la API); salir antes lo libera (2026-12-05).
- R8. Free: anuncio corto antes de desbloquear el intento N+1. Premium: sin anuncio. El número de intentos no cambia.
- R9. El resultado válido de una participación = el mejor intento **validado** por un revisor, con el valor que acepta (decisión #3, 2026-12-02; implementado en la Fase 4, ADR 0005). Pendientes, rechazados y abandonados no cuentan.

### Monedas
- R10. Se compran con dinero real (IAP de Apple/Google) o se ganan (rachas, actividad, recompensas).
- R10 (cifras, #7, 2026-12-03). 500 monedas al crear el perfil + 50 por semana de Liga con algún intento validado (una vez por semana) + 450 semanales (R11). Nada más gratis. Compras: Fase 8.
- R11. Cada semana de Liga suman **450 monedas al saldo general** (cubren las 3 entradas de Liga más caras), con recuperación de las semanas sin entrar desde la creación del perfil. La entrada de Liga se paga de las monedas; sin saldo → `insufficient_coins`. Ya no hay bonus reservado (economía v2, ADR 0009; los asientos `coins_league_bonus` quedan como historia).
- R12. Las monedas **no** compran diamantes, puntos de ranking, intentos ni huecos de Liga.
- R13. Usos válidos: entrada a Retos de Liga y Libres (de las monedas; sin saldo → `insufficient_coins`), cosméticos/personalización.

### Diamantes
- R14. **No se pueden comprar** por ninguna vía.
- R15. Se ganan por rendimiento en retos **validados** y se pagan **al cerrar la semana** (lunes siguiente 00:00 Madrid + 24 h), con la clasificación final; nunca al validar (un diamante gastado no se recupera). Fórmula: `diamonds_min + round((max − min) · puntos / 120)` con los puntos de R21. Liga: según el puesto final del grupo. Libre: puesto entre todos los resultados validados del reto. Una validación tras el cierre solo suma. La XP por puesto de Liga también llega con el cierre (`app.scripts.settle_weeks`, ADR 0009).
- R16. En Libres: **tope semanal** de diamantes por persona (`free_weekly_diamond_cap` = 200, provisional; 2026-12-03, ADR 0009): limita convertir monedas compradas en diamantes canjeables. Los de Liga no cuentan para el tope.
- R17. Fase 1: tienda de diamantes visible como "Próximamente"; sin canje real.

### Ranking y temporadas
- R18. El ranking competitivo se basa **exclusivamente** en puntos de Retos de Liga validados. Diamantes, XP, monedas y Premium no influyen.
- R19. Rankings: mensual (temporada), histórico (acumulado), amigos/grupo privado (mismos puntos de Liga) y por reto (reto + semana de Liga, el mismo grupo de R21, con la mejor marca validada). Amigos y grupos: Fase 7 (ADR 0008); por reto: ADR 0011.
- R19b. Visibilidad (ADR 0011, decidido 2026-12-05): cualquiera ve de cualquier jugador sus retos de Liga puntuados, su mejor marca **validada**, su puesto y puntos y sus récords. Lo que juega esta semana (intentos, pendientes, Libres activos) solo lo ven amigos y compañeros de grupo. Nunca vídeos ni intentos sueltos; un bloqueo oculta el perfil. Menores (#15): pendiente de revisión legal.
- R20. Temporada = 1 mes natural en hora de Madrid; la participación cuenta para la temporada en que se crea. El día 1 del mes siguiente es margen para validar; el día 2 a las 00:00 se congela (sus puntos ya no cambian) y se guarda la clasificación final. XP de fin de temporada al cerrarla (Fase 6). El historial queda visible (decisiones #1 y #12, ADR 0006).
- R21. Puntuación provisional por participación de Liga, por puesto dentro del grupo **mismo reto + misma semana de Liga** con intentos validados (#4). Se recalcula con cada validación hasta congelar la temporada. Empates: comparten puesto y puntos (#5). Podio fijo aunque haya pocos participantes (#6):

| Resultado | Puntos |
|---|---|
| 1.º | 120 |
| 2.º | 110 |
| 3.º | 105 |
| Top 5 % | ≈ 95 |
| Top 10 % | ≈ 90 |
| Top 20 % | ≈ 80 |
| Top 50 % | ≈ 50 |
| Top 70 % | ≈ 30 |
| Resto | bajo pero > 0 |

- Todo participante validado recibe puntos > 0.
- La escala final debe **suavizarse** entre percentiles (interpolación) para que resultados casi iguales no tengan saltos grandes. Implementar como función pura `score_for(rank, n_participants, config)` con tabla versionada en BD/config, testeada con casos límite (n=1, n=2, empates, n grande). Implementado en `apps/api/app/modules/ranking/scoring.py` (`r21-v1`); cada cambio de puntos va al libro inmutable `ledger_entries`.
- Empates, ventana de comparación y recálculo: decididos (#4, #5, ADR 0006).

### XP, niveles, logros, récords
- R22. XP = base por completar + bonus por posición + bonus de fin de temporada. **No se compra directamente.** Cifras (#9, provisionales): 50 por participación validada; Liga +50/+35/+25 podio, +15 top 10 %, +5 top 50 % (al cerrar la semana, R15); fin de temporada 1.000 / 500 (top 3) / 300 (top 10 %) / 150 (top 50 %) / 50.
- R23. Nivel acumulativo, nunca se reinicia. Nivel `n` exige `100·n·(n−1)/2` XP; se deriva de la XP. Desbloquea cosméticos, títulos, elementos visuales (fase futura).
- R24. Récord personal por reto compatible, en Liga y Libre (#10); mejorarlo genera la celebración «Nuevo récord» (compartible en la Fase 7).
- R25. Logros iniciales, **solo XP** (2026-12-03, ADR 0009): Primer reto (50) · 4 semanas consecutivas (200) · Primer podio (100) · 500 toques (150) · 10 triples (150) · Primeros 100 diamantes (50) · Ganador de temporada (500). Definidos como datos en `apps/api/app/modules/economy/achievements.py`; se ganan una vez y no se pierden. Subir varios niveles de golpe da UNA celebración (`from_level`, `level`, `xp_gained`).

### Free vs Premium
| | Free | Premium |
|---|---|---|
| Capacidad competitiva | Completa | **Idéntica** |
| Anuncios | Ligeros | No |
| Monedas | Generales limitadas | Extra semanales para Libres |
| Cosméticos | Estándar | Exclusivos |
| Social | Básico | Ligas privadas premium y funciones ampliadas |
| Retos | Estándar | Libres exclusivos |
- R26. Premium **nunca** da más huecos de Liga, más puntos, más intentos ni multiplicadores.
- R27. Ligas privadas (Premium) pueden dar recompensas internas (XP, diamantes, cosméticos, títulos) pero **no alteran el ranking global**.

### Social
- R28. Grupos privados con ranking interno (mismos puntos de Liga), comparativa y avisos de cambio de posición. Fase 7: 3 grupos por persona, 50 miembros, entrada por enlace o código; cualquier miembro puede avisar a amigos con «Invitar amigos» (aviso con «Unirme», uno por persona y código). **Chat aplazado** (moderación y menores, #15).
- R29. Cada resultado validado puede convertirse en pieza compartible con deep link al reto («Jorge ha conseguido 217 toques. ¿Quieres superarle?»). Solo resultados **validados**; el texto lleva enlace `nemea://` y, en invitaciones, también el código (WhatsApp no hace pulsables los esquemas propios).

## Validación y antitrampas
- Flujo: reservar intento en API → grabar desde cámara → URL de subida firmada → subir directo a Storage → confirmar en API (tamaño, tipo, duración) → `pending` → validación (admin en fase 1; detección automática es aspiración futura) → `validated|rejected` → puntos/recompensas.
- Las recompensas y puntos **solo** se conceden en la transición a `validated`, de forma idempotente.
- Grabar solo desde cámara dificulta pero no garantiza autenticidad: registrar metadatos y permitir revisión/reporte.

## Tabla "Permitido / No permitido" (úsala para revisar PRs)
| Permitido | Prohibido |
|---|---|
| Comprar monedas para Retos Libres | Comprar huecos de Liga |
| Comprar cosméticos | Comprar puntos de ranking |
| Premium sin anuncios | Más intentos clasificatorios por pagar |
| Premium con monedas extra para Libres | Multiplicadores de puntos |
| Retos Libres exclusivos | Comprar diamantes |
| Jugar más por diversión | Convertir dinero en posición global |

## Modelo de datos orientativo (no es definitivo)
`users/profiles`, `challenges` (disciplina, dificultad, max_attempts, coste, rango diamantes, métrica, unidad, mejor=mayor/menor, **league_eligible**), `seasons`, `league_weeks`, `participations` (user, challenge, mode, week, season, status), `attempts` (participation, n, video_object, result_value, status), `validations`, `ledger_entries` (user, asset: coins|coins_league_bonus (histórico)|diamonds|xp|ranking_points, delta, reason, ref, idempotency_key, created_at — inmutable), `balances` (proyección), `personal_records`, `achievements` + `user_achievements`, `groups` + `group_members`, `friendships`, `cosmetics` + `user_cosmetics`, `subscriptions`, `purchases` (recibos IAP verificados en servidor).
Restricciones en BD: unique de hueco Liga por (user, week, slot), check `slot BETWEEN 1 AND 3`, unique (participation, n), unique idempotency_key, FKs en todo.
