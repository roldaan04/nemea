# Feature `challenges` · Retos

**Responsabilidad:** catálogo de retos (`/challenges*` de la API): datos, pantallas de catálogo y
detalle, y las tarjetas que también usa Inicio.

| Archivo                             | Papel                                                                                         |
| ----------------------------------- | --------------------------------------------------------------------------------------------- |
| `api.ts`                            | `useChallengeCatalog` (paginado), `useChallengeHighlights`, `useChallenge`, claves y códigos. |
| `types.ts`                          | Tipos generados desde el OpenAPI (`ChallengeSummary`, `ChallengeDetail`…) y `CatalogFilter`.  |
| `labels.ts`                         | Etiquetas tolerantes de disciplina y dificultad (genérica si el código es nuevo) y duración.  |
| `describe.ts`                       | Frase accesible completa de un reto (título, modalidad, intentos, coste).                     |
| `screens/ChallengesScreen.tsx`      | Catálogo: pestañas Todos / Liga / Libres / Mis retos (`(tabs)/challenges`).                   |
| `screens/ChallengeDetailScreen.tsx` | Detalle (`challenges/[id]`): carga, 404 (o id no UUID), error y vista.                        |
| `screens/ChallengeDetailView.tsx`   | Vista del detalle: foto, modalidad, cifras, Descripción · Técnica y CTA.                      |
| `components/CatalogList.tsx`        | Lista virtualizada y paginada con todos sus estados.                                          |
| `components/ChallengeHero.tsx`      | Tarjeta destacada con foto, degradado, chips y flecha.                                        |
| `components/ChallengeCard.tsx`      | Tarjeta de lista con foto, título, descripción, chips y chevron.                              |
| `components/ChallengeChips.tsx`     | Fila de chips: modalidad («Liga» o «Solo libre»), intentos y coste.                           |
| `components/ChallengeStats.tsx`     | Intentos · Monedas · Diamantes con lectura completa.                                          |
| `components/DetailHero.tsx`         | Foto a sangre del detalle con botón «Volver».                                                 |
| `components/InfoBlock.tsx`          | Bloque de información con icono, encabezado y texto o lista.                                  |
| `__fixtures__/challenges.ts`        | Retos de ejemplo con la forma del contrato. Solo para tests (no entran en el bundle).         |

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
API no rompen apps instaladas: `labels.ts` muestra «Otros» / «Sin clasificar» para códigos nuevos.

**Fase 3:** la acción inferior del detalle y «Mis retos» los pone `features/participations`
(`StartChallengeFooter`, `MyParticipationsList`). «Ranking del reto» y favoritos, cuando existan
sus datos.
