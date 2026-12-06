# NEMEA · Decisiones pendientes

Claude Code: si una tarea depende de algo de esta lista, **pregunta** antes de asumir. Cuando se decida, muévelo a "Decidido" con fecha.

## Producto y reglas

## Validación
11. **Provisional (2026-12-02, ADR 0005):** validación manual por personal revisor; la detección automática queda como aspiración futura.
    - **Decidido por ahora (2026-12-05):** los retos que no se pueden validar solo con vídeo (100 metros y similares, con tiempo o distancia que el vídeo no mide bien) se quedan como «Solo libre».
    - **Idea futura, por profundizar:** aceptar como prueba el vídeo **más** una captura o export de una app de GPS tipo Strava (tiempo, distancia, ritmo). Antes de hacerlo hay que decidir qué apps se aceptan, cómo se verifica que la captura es del mismo esfuerzo y qué pasa con la privacidad de los datos de ubicación.
12. **Provisional (2026-12-02, ADR 0005):** sin plazo máximo de validación; el usuario ve «Pendiente de validar», «Validado» o «Rechazado: motivo». Los puntos tras cerrar una temporada ya están decididos (ver «Decidido», 2026-12-03).
13. **Provisional (2026-12-02, ADR 0005):** los vídeos se conservan mientras exista la cuenta (también los rechazados) y solo los ven los revisores con enlaces de 10 min; se borran todos al borrar la cuenta. Pendiente: plazo de retención definitivo (asesoría legal) y si se podrán compartir con amigos.

## Legal y tiendas
14. Viabilidad de la marca NEMEA (clases 9/41/42) y dominio definitivo antes de assets públicos.
    - **Fase 7 (2026-12-03):** los enlaces de invitación usan el esquema `nemea://`; los enlaces universales (https) esperan al dominio definitivo.
    - **Provisional (2026-11-04):** bundle id iOS y package Android `com.tuadministrativo.nemea`, scheme `nemea`, centralizados en `apps/mobile/src/shared/brand.ts`. Cerrar antes de la primera subida a tiendas (Fase 9): cambiarlos después crea una app nueva.
15. Tratamiento de menores más allá de la edad mínima (vídeos de personas, ranking público —desde el ADR 0011 con marcas validadas visibles—, chat de grupo). La edad mínima ya está decidida (ver «Decidido»). El chat de grupo queda aplazado hasta resolver esto (Fase 7, ADR 0008).
16. RGPD pendiente: base legal para vídeos, consentimiento de anuncios (UMP en UE, ATT en iOS, Fase 8) y política de privacidad definitiva. El consentimiento del registro ya está decidido (ver «Decidido»).
17. Compras: monedas y Premium deben ir por IAP de Apple/Google; ¿RevenueCat o integración directa?
18. Premios reales con diamantes (fase futura): revisar normativa de sorteos/juego para evitar que se considere apuesta. ⚠️ **Más urgente desde la economía v2 (2026-12-03, ADR 0009):** monedas comprables → retos → diamantes canjeables por premios reales puede tratarse como juego con dinero real (Ley 13/2011, guía 5.3 de Apple, políticas de Google Play). Revisión legal **antes de la Fase 8** y de cualquier canje.
23. Aviso de salud y responsabilidad en los Términos (retos físicos con riesgo de lesión). Lo redacta y revisa un profesional **antes de abrir la Liga**. Las condiciones de seguridad prácticas de cada reto ya están en el catálogo; no son texto legal.

## Deuda técnica de la auditoría de las Fases 0–2 (2026-11-08, aplazada)
26. **Reordenar destacados en el seed** (M2): intercambiar dos `featured_rank` en `seed_data.py` falla con `uq_challenges_featured_rank` (la restricción única se comprueba fila a fila). Hoy hay que hacerlo en dos pasos (vaciar uno y luego asignar). Opciones: restricción `DEFERRABLE INITIALLY DEFERRED` (migración) o poner a NULL los rangos que cambian antes del upsert.
28. **Vida máxima del token** (M10): la API acepta un `exp` lejano si Supabase lo firma (verificado con 10 años). Supabase controla `exp` (15 min en el panel); un tope propio (p. ej. `exp - iat ≤ 1 h`) sería defensa en profundidad.
29. **Marca y convenciones** (M11): el término `nemea` está fijo en `apps/api/app/modules/profiles/reserved.py`, fuera de `brand.ts` (renombrar la marca cuesta dos cambios, no uno). El commit `b0f54b4` está en español, contra la convención.
30. **Perfiles huérfanos tras un borrado incompleto o desde el panel de Supabase** (ADR 0002 §5): el perfil queda en la BD sin usuario en Auth. **Resuelto en parte (2026-12-03):** su username se libera solo cuando alguien lo pide (el perfil huérfano se borra entonces). Sigue pendiente una limpieza global (manual o job) para los huérfanos cuyo nombre nadie pide: siguen apareciendo en los rankings. Mientras tanto, borra las cuentas de prueba desde la app («Eliminar cuenta»), no desde el panel de Supabase.


32. **Tope semanal de diamantes en Libre** (ADR 0009): 200 por persona y semana, provisional. Ajustar con datos reales; decidir también si la recuperación de monedas semanales tiene tope (una cuenta inactiva acumula 450/semana: posible incentivo a granjas de cuentas cuando haya canje).

## Diseño
20. Colores de estado (success/warning/danger) propuestos en `tokens.ts`: validar en pantallas reales.

## Decidido
- **#19 · Tipografías y logos (2026-11-04):** Sora (titulares, cifras, wordmark) + Inter (UI). SVG definitivos del pack v1.0 en `docs/brand/logos/`.
- **#21 · Modo de color (2026-11-04):** v1 solo modo oscuro (`userInterfaceStyle: 'dark'`). Un modo claro futuro requeriría revisar tokens y contrastes.
- **Color del ranking (2026-11-04):** trofeo, coronas, podio y chip de Liga en `ranking`; `coins` exclusivo de monedas (un color, un significado).
- **#15 · Edad mínima (2026-11-05) — decidido, pendiente de revisión legal antes de publicar:** 14 años en v1. El registro pide la fecha de nacimiento y bloquea a menores con un mensaje claro (en la app y, sobre todo, en la API). La fecha es privada: nunca se devuelve ni se edita (correcciones por soporte).
- **#16 · Consentimiento en el registro (2026-11-05):** casilla obligatoria, no premarcada, de Términos y Política de privacidad, y casilla opcional de comunicaciones comerciales. Se guardan `terms_version`, `terms_accepted_at` (hora del servidor), `marketing_opt_in` y `marketing_opt_in_updated_at`. Textos legales provisionales. UMP/ATT de anuncios, en la Fase 8.
- **Borrado de cuenta (2026-11-05):** `DELETE /me` borra el perfil y el usuario de Supabase Auth; si Supabase falla, no se borra nada. Una lápida impide que un token aún vigente recree el perfil (ADR 0002).
- **Usernames (2026-11-05):** 3–20 caracteres `[a-z0-9_.]`, únicos sin distinguir mayúsculas, sin punto al inicio/final ni `..`, cambio una vez cada 30 días. Reservados: lista exacta y los términos `nemea`, `admin` y `soporte` como segmento inicial o final (`admin_juan`, `juan.admin`, `nemea2`); no los que solo los contienen dentro de una palabra (`administrativo`). **Primer cambio libre (confirmado 2026-11-08):** crear el perfil no cuenta como cambio; el primer cambio de username puede hacerse en cualquier momento y, a partir de ahí, uno cada 30 días.
- **Nombre visible (2026-11-08):** no puede usar `nemea`, `admin` ni `soporte` como palabra completa, sin distinguir mayúsculas, tildes ni formas de ancho completo («NEMEA Oficial», «Juan (admin)», «nemea2»); sí `Administrativo Pepe` o `Nemeafan`. Los nombres ya guardados no se revisan hasta que se editen. Los emojis compuestos con ZWJ (👨‍👩‍👧) siguen rechazados, porque el filtro de caracteres invisibles bloquea el ZWJ: se acepta así por ahora.
- **#22 · Chip Liga/Libre (2026-11-05):** cada reto tiene `league_eligible`. Si es `true`, el chip dice «Liga»; si es `false`, «Solo libre». La pestaña «Liga» del catálogo filtra `league_eligible = true`. El usuario sigue eligiendo Liga o Libre antes del primer intento (R1), pero solo en retos elegibles. Se implementa en la Fase 2.
- **Verificación de email y recuperación (2026-11-05):** código de 6 dígitos como vía principal; enlace `nemea://auth/callback?token_hash=…` como respaldo.
- **BD de producción (2026-11-05, provisional):** el Postgres del proyecto Supabase (esquema `public`, gestionado por Alembic), sin FK a `auth.users` (ADR 0002).
- **Pestaña «Libres» (2026-11-06):** filtra `league_eligible = false` (retos «Solo libre»). Los retos elegibles para Liga también se pueden jugar en modo Libre desde «Todos» o «Liga» (R1).
- **Catálogo inicial (2026-11-06, cifras provisionales):** Triples seguidos, Dominio de balón, Dominadas y Flexiones 1 minuto, elegibles para Liga; 100 metros, «Solo libre» hasta resolver la validación de tiempos con vídeo (#11); Precisión, en borrador (#24). Intentos, coste y diamantes en `seed_data.py`.
- **Imágenes del catálogo (2026-11-06):** bucket **público** `challenge-media` de Supabase Storage, con fotos de Pexels sin caras reconocibles (créditos en `docs/brand/fotos/`). Nunca contenido de usuarios (ADR 0003).
- **Inicio sin datos inventados (2026-11-06):** nivel, saldos y huecos de Liga se ocultan hasta que la API los tenga (Fases 3 y 5).
- **#1 · Semana de Liga (2026-12-02):** de lunes 00:00 a lunes 00:00, hora de Madrid (`Europe/Madrid`, con cambios de hora). Fechas en UTC en la BD; una única función la calcula (ADR 0004).
- **#2 · Hueco de Liga (2026-12-02):** se gasta al confirmar «Usar como reto de Liga» y no se puede deshacer. Si la semana acaba sin intentos, se pierde.
- **#3 · Resultado de la participación (2026-12-02):** cuenta el mejor intento (más repeticiones o menos tiempo, según el reto). Desde la Fase 4, el mejor intento validado.
- **#1 · Temporada (2026-12-03):** mes natural en hora de Madrid. Una participación cuenta para la temporada en que se crea. El día 1 del mes siguiente es margen para validar; el día 2 a las 00:00 la temporada se congela y pasa a ser «actual» la del mes en curso (ADR 0006).
- **#4 · Grupo de comparación (2026-12-03):** mismo reto y misma semana de Liga, solo con intentos validados. Los puntos se recalculan con cada validación hasta que se congela la temporada.
- **#5 · Empates (2026-12-03):** comparten el mejor puesto y los mismos puntos (ranking de competición «1, 2, 2, 4»).
- **#6 · Pocos participantes (2026-12-03):** podio fijo siempre (120/110/105; 120 si estás solo) y percentil interpolado para el resto. Tabla `r21-v1`, cifras provisionales que se ajustan con datos reales.
- **#12 · Puntos tras la temporada (2026-12-03):** una validación tras la congelación no da puntos a esa participación ni cambia los ya congelados; sí cuenta en el grupo para los demás.
- **Aplazado en la Fase 5 (2026-12-03):** ranking de amigos → Fase 7 (no hay amistades); XP de cierre de temporada → Fase 6 (necesita libro de XP y niveles, #9).
- **#10 · Retos Libres (2026-12-02):** sin límite, pero una sola participación Libre abierta por reto y usuario a la vez. El tope de diamantes (#8) se aplica en la Fase 6.
- **Intentos (2026-12-02, revisado el 2026-12-05):** el intento cuenta como gastado desde que se pulsa «Grabar» (la app avisa a la API y solo graba si responde; antitrampas). Antes, salir con la X lo libera: no cuenta y el siguiente vuelve a ser el mismo número (por si entras sin querer). Sin la marca no se puede subir vídeo ni registrar resultado. Límite asumido: una app manipulada podría marcar tarde, como el resto del antitrampas (ADR 0005). Las cotas del resultado manual (0–100.000 repeticiones, 1 ms–1 h) son técnicas y provisionales, no regla de producto.
- ~~**#7 · Coste de la Liga (2026-12-03):** bonus semanal reservado de 450 monedas.~~ **Sustituido el mismo día por la economía v2 (ADR 0009):** 450 monedas cada semana al saldo general (siempre, con recuperación), 500 de bienvenida y 50 de actividad semanal; nada más gratis. La Liga se paga de las monedas.
- **#8 · Diamantes (2026-12-03, revisado por ADR 0009):** se pagan al **cerrar la semana** (lunes siguiente 00:00 Madrid + 24 h), con la clasificación final; nunca al validar. Liga: mínimo + extra por puntos del puesto final. Libre: percentil frente a todos los resultados validados del reto, con **tope semanal** por persona (#32). Una validación tras el cierre solo suma.
- **#9 · XP y niveles (2026-12-03, cifras provisionales):** 50 XP por participación validada; Liga +50/+35/+25 podio, +15 top 10 %, +5 top 50 %; fin de temporada 1.000/500/300/150/50; nivel `n` = `100·n·(n−1)/2` XP. Logros (solo XP desde el ADR 0009): Primer reto 50, 4 semanas seguidas 200, Primer podio 100, 500 toques 150, 10 triples 150, 100 diamantes 50, Ganador de temporada 500.
- **#10 · Récords (2026-12-03):** cuentan Liga y Libre; mejorar un récord muestra «Nuevo récord».
- **#27 · Monedero sin uso (2026-12-03):** resuelto; `BalancePill` vuelve a Inicio con datos reales.
- **Social (2026-12-03, ADR 0008):** amistad mutua con solicitud, por `@usuario` exacto (sin buscador) o enlace de invitación. Un amigo ve puntos, nivel y récords validados, nunca vídeos. Se puede quitar y bloquear.
- **Grupos privados (2026-12-03):** cualquiera crea hasta 3, de hasta 50 miembros; se entra por enlace o código; el dueño expulsa y regenera el código; ranking mensual e histórico. Sin chat (#15).
- **Avisos (2026-12-03):** feed en la app + push de Expo (solicitudes, altas en grupo, «te han superado», récord batido).
- **#24 y #25 · Catálogo v2 (2026-12-06):** aprobado (`docs/catalogo-propuesta.md`). «Precisión» se sustituye por «Tiros libres seguidos» (Liga, techo alto); reglas aclaradas: Triples (cualquier línea de 3, talla libre, cuentan los pies al despegar), Dominio de balón (cualquier superficie; 10 min es la marca máxima), 100 metros (Solo libre; el revisor mide el tiempo a la décima), Dominadas (barbilla por encima, sin lastre ni ayudas, sin límite de 5 s) y Flexiones (paras cuando quieras; cuentan las válidas del minuto). Cifras sin cambios. «Plancha máxima» y «Comba 1 minuto», aplazados.
- **#31 · Preferencias de avisos (2026-12-05):** el usuario silencia el push por categoría (social, validaciones, recordatorios, ranking, logros) y tiene horas de silencio de 22:00 a 9:00 en hora de Madrid, activables. En silencio, el push se aplaza a las 9:00; el feed recibe siempre todo. Avisos nuevos: intento validado (con puesto y puntos), no validado (con motivo), recordatorio de Liga el sábado a las 18:00 si quedan huecos y logro desbloqueado. Implementado en ADR 0013.
- **Panel de revisión (2026-12-05, ADR 0012):** web propia (`apps/admin`) sobre la misma API, con 2FA obligatorio (TOTP), auditoría inmutable y sesión que caduca por inactividad.
- **Social, corrección (2026-12-03, ADR 0009):** se ve el perfil de quien te pide amistad (para decidir); cualquier miembro invita a amigos a un grupo ya creado (aviso con «Unirme», uno por persona y código).
- **Subida de nivel (2026-12-03):** una sola celebración con el salto entero y la XP ganada.
- **Visibilidad del ranking y perfiles (2026-12-05, ADR 0011):** mixta. Cualquiera ve retos de Liga puntuados, mejor marca validada, puesto, puntos y récords de cualquier jugador; lo que juega esta semana, solo amigos y compañeros de grupo. Perfil ajeno de solo lectura. Ranking por reto = reto + semana de Liga. Afecta a #15 (menores): revisar antes de publicar.
- **Enlaces (2026-12-03):** esquema `nemea://` ya; el texto compartido incluye también el código. Universales con el dominio (#14).

