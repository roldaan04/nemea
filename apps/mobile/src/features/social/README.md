# Feature `social` · Amigos, grupos e invitaciones

**Responsabilidad:** la pestaña Amigos y las pantallas sociales de la Fase 7 (ADR 0008,
pantallas.md §7). Todo lo decide la API (amistad mutua, bloqueos, límites de grupos); el móvil
solo muestra el estado y lanza las acciones.

| Archivo                                          | Papel                                                                                                                                                                                    |
| ------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `api.ts`                                         | `socialKeys` y hooks de amigos, solicitudes, código de invitación, bloqueos y grupos. `invalidateSocial` refresca también el ranking de amigos.                                          |
| `links.ts`                                       | `appLink` (ruta → `nemea://…` con el esquema de `brand.ts`), `formatCode`, textos de invitación (enlace + código) y `safeAppPath` (lista blanca).                                        |
| `share.ts`                                       | Compartir texto con la hoja nativa y copiar códigos (`expo-clipboard`).                                                                                                                  |
| `pendingLink.ts` / `PendingLinkHandler`          | Enlace de invitación abierto sin sesión: se guarda (en memoria) y se abre cuando la app está lista. Lo usa `navigation/LinkGate`.                                                        |
| `screens/FriendsScreen`                          | Pestaña Amigos: segmentos Amigos · Grupos · Actividad (`?tab=` abre uno).                                                                                                                |
| `screens/FriendProfileScreen`                    | `/users/[id]`: puntos, nivel y récords validados de un amigo o de quien te pide amistad (nunca vídeos); quitar, aceptar/rechazar y bloquear.                                             |
| `screens/GroupScreen` / `CreateGroupScreen`      | `/groups/[id]` (ranking mensual/histórico, invitación por código o «Invitar amigos» con `InviteFriendsSheet`, miembros; el creador expulsa, regenera el código y borra) y `/groups/new`. |
| `screens/JoinGroupScreen` / `RedeemInviteScreen` | `/join/[code]` (vista previa y «Unirme») e `/invite/[code]` (añadir amigo por enlace).                                                                                                   |
| `screens/BlockedUsersScreen`                     | `/blocks`: desbloquear.                                                                                                                                                                  |
| `components/`                                    | `UserRow`, `InviteCard`, `AddFriendForm` (nombre exacto, sin buscador), `RequestsSection`, `FriendsSection`, `GroupsSection`, `CircleRanking`.                                           |

**Reglas:** R19 (rankings de amigos y grupos con los mismos puntos de Liga), R28 (grupos privados:
3 creados por persona, 50 miembros, sin chat) y R29 (compartir con enlace y código). Las
acciones que no se deshacen solas (quitar, bloquear, salir, expulsar, borrar) piden confirmación.
Los errores llegan ya en español desde la API (`messages.ts`).
