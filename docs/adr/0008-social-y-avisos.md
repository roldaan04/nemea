# ADR 0008 · Social y viralidad: amigos, grupos privados, avisos y piezas compartibles

- **Estado:** aceptado
- **Fecha:** 2026-12-03
- **Fase:** 7 (social y viralidad)

## Contexto

Hasta la Fase 6 se competía solo en el ranking global. La Fase 7 añade el círculo cercano:
amigos, grupos privados con su ranking (R19, R28), avisos de cambio de posición y resultados
compartibles con enlace al reto (R29). El usuario decidió el 2026-12-03 las opciones recomendadas
de cada duda (ver `decisiones-pendientes.md`, «Decidido»).

La parte social no concede nada competitivo ni económico: los rankings de círculo usan **los
mismos puntos de Liga** que el global y ningún endpoint social escribe en el libro.

## Decisiones

### 1. Amistad mutua con solicitud
- Una fila por pareja (`friendships`, `user_low < user_high`, `pending`/`accepted`); el cerrojo de
  pareja (`lock_pair`, espacio 1004) evita duplicados y resuelve dos solicitudes cruzadas
  simultáneas en una amistad aceptada.
- **Sin buscador:** se añade por `@usuario` exacto o con la invitación personal
  (`/invite/{código}`), que crea la amistad al abrirla. Menos acoso y nada de enumerar usuarios.
- **Qué ve un amigo:** nivel, puntos de la temporada y del histórico y récords validados. **Nunca
  vídeos** ni intentos sueltos (los vídeos siguen solo para revisores, #13).
- **Bloqueo** en cualquier sentido: borra amistad o solicitud, impide nuevas e invitaciones y
  silencia avisos. Al bloqueado se le responde «no existe». Desbloquear no restaura nada.

### 2. Grupos privados sin chat (R28)
- Cualquiera crea hasta **3** grupos de hasta **50** miembros (`SOCIAL_V1`, configuración
  versionada). Se entra con código o enlace (`/join/{código}`); el dueño expulsa, regenera el código,
  renombra y borra. Si el dueño sale o borra la cuenta, el grupo pasa al miembro más antiguo.
- Ranking mensual e histórico del grupo (`circle_ranking`), incluidos los miembros con 0 puntos.
- El cupo de miembros lo protege `SELECT … FOR UPDATE` de la fila del grupo; el de grupos propios,
  el cerrojo del usuario.
- **Sin chat:** exige moderación y un tratamiento de menores que no está decidido (#15).

### 3. Avisos: feed propio + push de Expo (patrón outbox)
- `activity_events` es a la vez la entrada del feed y la cola de push: el aviso se inserta en la
  misma transacción que el hecho. El envío va tras la respuesta (`BackgroundTasks`) y
  `app.scripts.send_notifications` reintenta lo pendiente (máx. 3 intentos; más de 1 h, no se
  empuja). Sin colas ni workers (YAGNI).
- Tipos: solicitud, amistad aceptada, alta en tu grupo, **te han superado** (amigos ∪ compañeros de
  grupo, al cruzar en la temporada de la validación) y **han batido tu récord** (solo amigos).
- En el móvil, `expo-notifications` se carga de forma perezosa y **no se usa en Expo Go** (sin push
  remoto desde el SDK 53) ni en simuladores; el feed funciona siempre. El permiso se pide solo al
  pulsar «Activar avisos» y el token se da de baja al cerrar sesión.

### 4. Enlaces `nemea://` ahora, universales con el dominio
- La API devuelve **rutas de la app sin esquema** (`/join/ABCD2345`); el móvil añade el esquema de
  `brand.ts`. Renombrar la marca no toca la API ni los avisos guardados.
- WhatsApp no hace pulsables los esquemas propios: los textos llevan también el **código** para
  escribirlo en Amigos. Los enlaces universales (https) llegan con el dominio definitivo (#14).
- Un enlace abierto sin sesión se recuerda (en memoria) y se abre al terminar la entrada
  (`LinkGate` + `PendingLinkHandler`). Las rutas recibidas por push o feed pasan por una lista
  blanca (`safeAppPath`).

### 5. Pieza compartible (R29)
- Solo un resultado **validado** (`best_result`) se puede compartir: imagen de marca capturada con
  `react-native-view-shot` y compartida con `expo-sharing`, o texto con el enlace al reto (las apps
  de mensajería no adjuntan texto a una imagen).

## Alternativas descartadas
- **Seguir sin reciprocidad (modelo «seguidor»):** expone rankings y récords a desconocidos.
- **Buscador de usuarios:** facilita el acoso y la enumeración de cuentas.
- **Chat de grupo:** moderación, denuncias y menores sin resolver.
- **Cola dedicada (Redis, workers) para push:** innecesaria con el volumen actual; el outbox y un
  cron con el script bastan.
- **Universal links ya:** requieren dominio y ficheros de asociación; el dominio sigue en revisión.

## Consecuencias
- Migración 0009 (`friendships`, `user_blocks`, `friend_invites`, `groups`, `group_members`,
  `activity_events`, `push_tokens`). Borrar la cuenta borra el rastro social y traspasa los grupos.
- Push real necesita una build de desarrollo de EAS (`EAS_PROJECT_ID`) y credenciales FCM/APNs.
- Deuda: no se consultan los *receipts* de Expo; sin preferencias ni horas de silencio (#31);
  renombrar grupo tiene API pero no pantalla; el enlace pendiente se pierde si se cierra la app.
