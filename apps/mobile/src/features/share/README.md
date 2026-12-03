# Feature `share` · Pieza compartible de un resultado

**Responsabilidad:** R29: compartir un resultado **validado** como imagen de marca o como texto con
enlace al reto (ADR 0008, nemea-design §8).

| Archivo                | Papel                                                                                                                        |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `message.ts`           | Texto del resultado: `@usuario`, resultado, reto y enlace `nemea://challenges/{id}`. Sin más datos personales.               |
| `ShareCard.tsx`        | Tarjeta con wordmark, cifra grande y eslogan; es lo que se captura (`collapsable={false}` para Android).                     |
| `capture.ts`           | Captura con `react-native-view-shot` y comparte con `expo-sharing`; devuelve `false` si el dispositivo no comparte archivos. |
| `ShareResultSheet.tsx` | Vista previa con «Compartir imagen» y «Compartir texto con enlace» (WhatsApp no adjunta texto a una imagen).                 |

Se abre desde la participación (`ParticipationScreen`) solo cuando hay `best_result`.
