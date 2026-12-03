# Módulo `social` · Amigos, bloqueos, invitaciones y grupos privados

**Responsabilidad:** la capa social de la Fase 7 (ADR 0008): amistad mutua con solicitud,
invitaciones personales, bloqueos y grupos privados con ranking (R19, R28). No concede nada
competitivo ni económico (R18).

| Archivo | Papel |
|---|---|
| `policy.py` | `SOCIAL_V1`: 3 grupos propios de hasta 50 miembros, nombre de 3–40 caracteres; generador y normalizador de códigos (8 caracteres sin confundibles). |
| `models.py` | `Friendship` (una fila por pareja, `user_low < user_high`, `pending`/`accepted`), `UserBlock`, `FriendInvite`, `Group`, `GroupMember`. |
| `circle.py` | API pública para otros módulos: `friends_of`, `group_mates_of`, `circles_of`, `are_friends`, `blocked_between`. |
| `friends.py` | Solicitudes, aceptar/rechazar/cancelar, quitar amigo, invitación personal, bloqueos. |
| `groups.py` | Crear, listar, detalle, renombrar, borrar, entrar por código, salir (traspaso), expulsar, regenerar código y traspaso al borrar cuenta. |
| `standing.py` | Perfil de un amigo (nivel, puntos, récords validados) y rankings de amigos y de grupo. |
| `codes.py` | Código de invitación libre en ambos espacios (un código, un destino). |
| `router.py` | `/friends…`, `/me/invite-code…`, `/blocks…`, `/groups…`, `/rankings/friends`, `/groups/{id}/ranking`. |

## Reglas
- **Solicitud** solo por nombre de usuario exacto (no hay buscador: menos acoso y enumeración).
  Si el otro ya te la había enviado, queda aceptada. Repetirla no duplica nada ni el aviso.
- **Invitación personal** (`/invite/{código}`): abrirla crea la amistad aceptada (uno comparte, el
  otro abre). Regenerar el código invalida el anterior.
- **Bloqueo** (en cualquier sentido): borra amistad o solicitud, impide solicitudes e invitaciones
  y silencia avisos. Al bloqueado se le responde «no existe». Desbloquear no restaura la amistad.
- **Qué ve un amigo:** nivel, puntos de la temporada y del histórico y récords validados. Nunca
  vídeos ni intentos sueltos.
- **Grupos:** cualquiera crea hasta 3, de hasta 50 miembros (Premium podría ampliar en la Fase 8;
  nunca da puntos). Se entra por código o enlace (`/join/{código}`); cualquier miembro lo ve para
  compartirlo. El dueño renombra, expulsa (quien sale puede volver con el código: regenéralo),
  regenera el código y borra. Si el dueño sale o borra la cuenta, pasa al miembro más antiguo; si
  no queda nadie, el grupo se borra. Sin chat (moderación y menores, #15).
- **Rankings de círculo (R19):** mismos puntos de Liga (`ranking.circle_ranking`), puestos dentro
  del círculo, incluidos los de 0 puntos. `scope=season` (por defecto la actual) o `all_time`.

## Avisos que genera
`friend_request`, `friend_accepted` y `group_joined` (al dueño), vía `notifications.events.notify`
en la misma transacción. El envío por push se programa tras la respuesta (`schedule_push`).

## Concurrencia
- Amistades: cerrojo de PAREJA (`core.locks.lock_pair`, espacio 1004); solo se toca esa fila. Dos
  solicitudes cruzadas simultáneas terminan en una amistad aceptada.
- Crear grupo: cerrojo del usuario (cupo de grupos propios).
- Entrar, salir, expulsar, renombrar, regenerar y borrar: `SELECT … FOR UPDATE` de la fila del
  grupo (cupo de miembros). Borrar la cuenta toma antes el cerrojo del usuario (usuario → grupo).
- Tests: `tests/social/test_concurrency.py`.

## Dependencias
`profiles` (perfil público y normalización del usuario), `economy` (nivel y récords), `ranking`
(puntos de círculo), `notifications` (avisos).
