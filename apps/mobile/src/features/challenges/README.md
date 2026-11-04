# Feature `challenges` · Retos

**Responsabilidad:** representación de retos en la UI. En la Fase 0 solo contiene piezas de
presentación usadas por Inicio; el catálogo, el detalle y sus datos llegan en la Fase 2.

| Archivo                         | Papel                                                                      |
| ------------------------------- | -------------------------------------------------------------------------- |
| `types.ts`                      | `ChallengeSummary`: forma prevista del resumen de reto que enviará la API. |
| `describe.ts`                   | Frase accesible completa de un reto (título, modalidad, intentos, coste).  |
| `components/ChallengeHero.tsx`  | Tarjeta destacada con foto, degradado, chips y flecha.                     |
| `components/ChallengeCard.tsx`  | Tarjeta de lista con foto, título, descripción, chips y chevron.           |
| `components/ChallengeChips.tsx` | Fila de chips: modalidad, intentos y coste.                                |

**Reglas que refleja:** intentos definidos por el reto e iguales para todos (R6); recompensa de
diamantes por rendimiento (R15). El móvil solo los muestra.

**Pendiente:** semántica del chip Liga/Libre en listados (decisiones-pendientes #22).
