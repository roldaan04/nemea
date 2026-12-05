# Feature `participations` · Liga semanal y participaciones

**Responsabilidad:** elegir un reto como Liga o Libre, los huecos de Liga de la semana, «Mis retos»
y la pantalla de cada participación. El backend decide huecos, disponibilidad y estados (ADR
0004); el móvil solo los muestra.

| Archivo                                                        | Papel                                                                                                                                                                                         |
| -------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `api.ts`                                                       | `useLeagueWeek`, `useChallengeAvailability`, `useMyParticipations` (paginado), `useParticipation`, `useCreateParticipation` y `applyParticipation` (caché).                                   |
| `idempotency.ts`                                               | `useIntentKey`: una clave por intención (al abrir la confirmación), reutilizada en reintentos y dobles toques.                                                                                |
| `format.ts`                                                    | Resultado legible (`30 triples`, `11,95 s`) y etiquetas tolerantes de estados.                                                                                                                |
| `components/ConfirmParticipationSheet.tsx`                     | Liga o Libre, con la regla irreversible explicada, coste (ambas de tus monedas; sin saldo, `insufficient_coins`), motivos de bloqueo, calentamiento y seguridad.                              |
| `components/StartChallengeFooter.tsx`                          | Acción del detalle: «Continuar intento», «Continuar reto», «Comenzar reto» o bloqueo explicado.                                                                                               |
| `components/ParticipationCard.tsx`, `MyParticipationsList.tsx` | «Mis retos»: mejor marca validada, puesto y puntos en el reto esta semana («2.º de 5 · +110 pts», ADR 0011), intentos que quedan y por validar; «Continuar intento» si hay uno en curso.      |
| `screens/ParticipationScreen.tsx`                              | `/participations/[id]`: estado, intentos con su validación, mejor validado, recompensas (`ParticipationRewards`: diamantes y XP de puesto al cerrar la semana) y «Empezar/Continuar intento». |
| `__fixtures__/participations.ts`                               | Datos de ejemplo con la forma del contrato. Solo para tests.                                                                                                                                  |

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

**Ejecución con vídeo (Fase 4):**

- `ParticipationScreen` muestra cada intento con su validación (pendiente, validado o rechazado
  con motivo) y el **mejor resultado validado**. Ofrece «Empezar intento N/M» o «Continuar intento».
- `RecordAttemptScreen` (`/participations/[id]/record`, pantalla completa) sigue estos pasos:
  1. Pide el permiso de cámara, nunca el de micrófono.
  2. Graba sin audio, una sola vez por intento, con el tiempo fijo del reto más 10 s (o 10 min
     como máximo) y 48 MB de tope.
  3. Pide el resultado.
  4. Sube el vídeo directamente a Storage (`videoUpload.ts`: URL firmada por la API y `PUT`
     nativo con progreso).
  5. Envía el resultado a validar.

  La X sale del intento, previa confirmación: antes de pulsar «Grabar» no lo gasta («¿Salir sin
  grabar?»); desde que se graba, cuenta como gastado. «Grabar» llama antes a
  `useStartRecording` y la cámara solo arranca si la API responde.

- `recordings.ts` (Zustand, solo en memoria) guarda la grabación pendiente de enviar por intento,
  para reintentar la subida sin repetir la grabación.
- `policy.ts` es un espejo de las cotas técnicas de la API, solo para avisar antes.
