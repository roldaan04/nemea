# Feature `participations` · Liga semanal y participaciones

**Responsabilidad:** elegir un reto como Liga o Libre, los huecos de Liga de la semana, «Mis retos»
y la pantalla de cada participación. El backend decide huecos, disponibilidad y estados (ADR
0004); el móvil solo los muestra.

| Archivo                                                        | Papel                                                                                                                                                       |
| -------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `api.ts`                                                       | `useLeagueWeek`, `useChallengeAvailability`, `useMyParticipations` (paginado), `useParticipation`, `useCreateParticipation` y `applyParticipation` (caché). |
| `idempotency.ts`                                               | `useIntentKey`: una clave por intención (al abrir la confirmación), reutilizada en reintentos y dobles toques.                                              |
| `format.ts`                                                    | Resultado legible (`30 triples`, `11,95 s`) y etiquetas tolerantes de estados.                                                                              |
| `components/ConfirmParticipationSheet.tsx`                     | Liga o Libre, con la regla irreversible explicada, motivos de bloqueo, calentamiento y seguridad.                                                           |
| `components/StartChallengeFooter.tsx`                          | Acción del detalle: «Continuar intento», «Continuar reto», «Comenzar reto» o bloqueo explicado.                                                             |
| `components/ParticipationCard.tsx`, `MyParticipationsList.tsx` | «Mis retos», con «Continuar intento» si hay uno en curso.                                                                                                   |
| `screens/ParticipationScreen.tsx`                              | `/participations/[id]`: estado, intentos y mejor resultado (provisional).                                                                                   |
| `__fixtures__/participations.ts`                               | Datos de ejemplo con la forma del contrato. Solo para tests.                                                                                                |

**Reglas que refleja (las aplica la API):**

- R1: modalidad elegida antes del primer intento.
- R1b: Liga solo en retos elegibles.
- R2: 3 huecos (número que da la API).
- R3: el hueco se gasta al confirmar y no se deshace.
- R9: mejor resultado.

**Idempotencia:** la clave se genera con `expo-crypto` (UUID v4 sin guiones) al montar la hoja de
confirmación. Un reintento o un doble toque la reutilizan; volver a abrir la hoja es una intención
nueva.

**Compatibilidad:** `state`, `status` y `reason` son `string`; los valores nuevos se muestran con una
etiqueta genérica.

**Pendiente (Bloque 4):** la pantalla de participación pasa a ser la de ejecución (empezar,
registrar y abandonar intentos, con cuenta atrás si el reto tiene tiempo fijo).
