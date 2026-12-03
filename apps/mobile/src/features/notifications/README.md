# Feature `notifications` · Feed de actividad y push

**Responsabilidad:** avisos sociales y competitivos de la Fase 7 (ADR 0008): solicitudes de
amistad, amistades aceptadas, altas en grupos, «te han superado» y «han batido tu récord».

| Archivo                      | Papel                                                                                                                                                                          |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `api.ts`                     | `useActivity` (paginado), `useUnreadActivity` (cada 60 s; distintivo de la tab), `useMarkActivityRead` (optimista), alta/baja de tokens push.                                  |
| `push.ts`                    | Disponibilidad, permiso, registro del token de Expo y escucha de avisos. `expo-notifications` se carga de forma perezosa.                                                      |
| `PushSetup.tsx`              | Montado en `AppRoot` con la app lista: renueva el registro, abre la ruta del aviso pulsado (`safeAppPath`) y da de baja el token al salir.                                     |
| `components/ActivitySection` | Segmento Actividad de la pestaña Amigos: feed con estados y `PushPrompt`.                                                                                                      |
| `components/ActivityRow`     | Un aviso: icono por tipo (uno desconocido usa el genérico), texto y hace cuánto. Los no leídos se marcan con borde y punto, no solo con color.                                 |
| `components/PushPrompt`      | «Activar avisos»: solo si el dispositivo puede recibir push y el permiso no está concedido; el permiso se pide al pulsarlo. En Expo Go o simulador no aparece (basta el feed). |

**Límites:** en Expo Go no hay push remoto; hace falta una build de desarrollo de EAS con
`EAS_PROJECT_ID` (ver `docs/supabase/prueba-manual-fases-1-3.md` §7). El feed funciona siempre.
Las rutas de los avisos vienen de la API sin esquema y pasan por la lista blanca de `links.ts`.
