# Feature `challenges` · Retos

**Responsabilidad:** datos y piezas de UI del catálogo de retos (`/challenges*` de la API). En el
Bloque 2 de la Fase 2: capa de datos y tarjetas; las pantallas de catálogo y detalle llegan en el
Bloque 3.

| Archivo                         | Papel                                                                                        |
| ------------------------------- | -------------------------------------------------------------------------------------------- |
| `api.ts`                        | `useChallengeCatalog` (paginado), `useChallengeHighlights`, `useChallenge` y sus claves.     |
| `types.ts`                      | Tipos generados desde el OpenAPI (`ChallengeSummary`, `ChallengeDetail`…) y `CatalogFilter`. |
| `describe.ts`                   | Frase accesible completa de un reto (título, modalidad, intentos, coste).                    |
| `components/ChallengeHero.tsx`  | Tarjeta destacada con foto, degradado, chips y flecha.                                       |
| `components/ChallengeCard.tsx`  | Tarjeta de lista con foto, título, descripción, chips y chevron.                             |
| `components/ChallengeChips.tsx` | Fila de chips: modalidad («Liga» o «Solo libre»), intentos y coste.                          |
| `__fixtures__/challenges.ts`    | Retos de ejemplo con la forma del contrato. Solo para tests (no entran en el bundle).        |

**Datos**

- `useChallengeCatalog(filter)`: `useInfiniteQuery` con cursor opaco. Pestañas → `league_eligible`:
  `all` (sin filtro), `league` (`true`), `soloFree` (`false`, decisión #22). `data` es la lista
  aplanada; `fetchNextPage` usa el `next_cursor` de la última página (la API lo liga al filtro).
- `staleTime` de 5 min: el catálogo cambia poco.
- Reintentos globales (`shouldRetry`): nunca repite 4xx (`challenge_not_found`, `invalid_cursor`).
- Las imágenes llegan como URL pública (`image_url`, bucket `challenge-media`); si aún no existen,
  `Photo` muestra su fondo `surface`.

**Reglas que refleja:** chip «Liga» solo en retos elegibles (R1b, decisión #22); intentos definidos
por el reto e iguales para todos (R6); diamantes por rendimiento (R15). El móvil solo los muestra.

**Compatibilidad:** `discipline`, `difficulty` y `metric.kind` son `string`: valores nuevos de la
API no rompen apps instaladas. Las etiquetas de disciplina y dificultad (con alternativa genérica)
llegan con las pantallas que las muestran (Bloque 3).
