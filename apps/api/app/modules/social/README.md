# Módulo `social` · Amigos, bloqueos, invitaciones y grupos privados

**Responsabilidad:** la capa social de la Fase 7 (ADR 0008): amistad mutua con solicitud,
invitaciones personales, bloqueos y grupos privados con ranking (R19, R28). No concede nada
competitivo ni económico (R18).

| Archivo | Papel |
|---|---|
| `policy.py` | `SOCIAL_V1`: 3 grupos propios de hasta 50 miembros, nombre de 3–40 caracteres; generador y normalizador de códigos (8 caracteres sin confundibles). |
| `models.py` | `Friendship` (una fila por pareja, `user_low < user_high`, `pending`/`accepted`), `UserBlock`, `FriendInvite`, `Group`, `GroupMember`. |
| `circle.py` | API pública para otros módulos: `friends_of`, `group_mates_of`, `circles_of`, `are_friends`, `relationship`, `blocked_between`. |
| `friends.py` | Solicitudes, aceptar/rechazar/cancelar, quitar amigo, invitación personal, bloqueos. |
| `groups.py` | Crear, listar, detalle, renombrar, borrar, entrar por código, salir (traspaso), expulsar, regenerar código y traspaso al borrar cuenta. |
| `group_invites.py` | Invitar a amigos a un grupo ya creado: aviso con enlace «Unirme», uno por persona y código. |
| `standing.py` | Perfil de un amigo (`/friends/{id}`, *deprecated*) y rankings de amigos y de grupo. |
| `players.py` | Perfil de cualquier jugador (ADR 0011): `find_player` (por id o usuario), `player_relationship` y `player_profile` con desglose de puntos, puesto del mes, récords, historial de temporadas cerradas (`season_history`, de `season_standings`), racha de semanas de Liga (`streak`, `economy.achievements.league_streak`) y, solo para su círculo, `in_play`. |
| `codes.py` | Código de invitación libre en ambos espacios (un código, un destino). |
| `router.py` | `/friends…`, `/me/invite-code…`, `/blocks…`, `/groups…` (incl. `POST /groups/{id}/invites`), `/rankings/friends`, `/groups/{id}/ranking`, `/players/{id}` y `/players/by-username/{username}`. |

## Reglas
- **Solicitud** solo por nombre de usuario exacto (no hay buscador: menos acoso y enumeración).
  Si el otro ya te la había enviado, queda aceptada. Repetirla no duplica nada ni el aviso.
- **Invitación personal** (`/invite/{código}`): abrirla crea la amistad aceptada (uno comparte, el
  otro abre). Regenerar el código invalida el anterior.
- **Bloqueo** (en cualquier sentido): borra amistad o solicitud, impide solicitudes e invitaciones
  y silencia avisos. Al bloqueado se le responde «no existe». Desbloquear no restaura la amistad.
- **Perfil de jugador (ADR 0011, visibilidad mixta):** cualquiera ve nivel, puntos y puesto del
  mes, histórico, de dónde salen los puntos (reto, marca validada, puesto, puntos) y récords.
  `in_play` (lo que juega esta semana) solo para `me`, `friend` y `group_mate`; si no, `null`.
  Con `relationship: none`, `user_id` sale `null`. Un bloqueo en cualquier sentido → `404
  user_not_found`. Test: `tests/social/test_player_profile.py`.
- **Qué ve un amigo (`/friends/{id}`, *deprecated*, se mantiene por las apps instaladas):** nivel, puntos de la temporada y del histórico y récords validados. Nunca
  vídeos ni intentos sueltos. Lo mismo ve quien **recibe** una solicitud pendiente del perfil de
  quien la envía (`relationship: incoming_request`), para decidir si acepta; enviar una solicitud
  no da acceso al perfil del otro.
- **Grupos:** cualquiera crea hasta 3, de hasta 50 miembros (Premium podría ampliar en la Fase 8;
  nunca da puntos). Se entra por código o enlace (`/join/{código}`); cualquier miembro lo ve para
  compartirlo. El dueño renombra, expulsa (quien sale puede volver con el código: regenéralo),
  regenera el código y borra. Si el dueño sale o borra la cuenta, pasa al miembro más antiguo; si
  no queda nadie, el grupo se borra. Sin chat (moderación y menores, #15).
- **Invitar amigos a un grupo:** cualquier miembro elige amigos que aún no están; cada uno recibe
  un aviso `group_invite` que abre `/join/{código}`. No hay invitación guardada ni pendiente: se
  entra con el código como siempre. Ids que no valen (no amigo, ya miembro, bloqueo) se ignoran
  sin error; un aviso por (grupo, persona, código), así repetir no es spam.
- **Rankings de círculo (R19):** mismos puntos de Liga (`ranking.circle_ranking`), puestos dentro
  del círculo, incluidos los de 0 puntos. `scope=season` (por defecto la actual) o `all_time`.

## Avisos que genera
`friend_request`, `friend_accepted`, `group_joined` (al dueño) y `group_invite`, vía `notifications.events.notify`
en la misma transacción. El envío por push se programa tras la respuesta (`schedule_push`).

## Concurrencia
- Amistades: cerrojo de PAREJA (`core.locks.lock_pair`, espacio 1004); solo se toca esa fila. Dos
  solicitudes cruzadas simultáneas terminan en una amistad aceptada.
- Crear grupo: cerrojo del usuario (cupo de grupos propios).
- Entrar, salir, expulsar, renombrar, regenerar, borrar e invitar: `SELECT … FOR UPDATE` de la fila del
  grupo (cupo de miembros). Borrar la cuenta toma antes el cerrojo del usuario (usuario → grupo).
- Tests: `tests/social/test_concurrency.py`.

## Dependencias
`profiles` (perfil público y normalización del usuario), `economy` (nivel y récords), `ranking`
(puntos de círculo), `notifications` (avisos).
