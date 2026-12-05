# `src/shared`

Código transversal de la app. **No importa nunca de `src/features/`** (dependencias en una sola
dirección: `features` → `shared`).

| Carpeta / archivo | Responsabilidad                                                                                                                                                                                                                                                                                                                                                             |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `theme/`          | `tokens.ts` (única fuente de estilos, idéntica a la de la skill `nemea-design`), fuentes, tema de navegación.                                                                                                                                                                                                                                                               |
| `brand.ts`        | Nombre, slogan, scheme e identificadores de tienda. Única fuente de la marca.                                                                                                                                                                                                                                                                                               |
| `components/`     | Componentes base de `componentes.md`: `AppText`, `AppIcon`, `StatBadge`, `LeagueBadge`, `RewardIcon`, `Avatar`, `Button`, `Card`, `Chip`, `EmptyState`, `ErrorState`, `Photo`, `Screen`, `SectionHeader`, `SegmentedTabs`, `Skeleton`, `StatTile`, `TabBar`, formularios (`TextField`, `Checkbox`, `CodeField`), `OfflineBanner` y logos (`Isotipo`, `Lambda`, `Wordmark`). |
| `icons/`          | `registry.ts`: nombre semántico → icono de Phosphor importado por ruta (ADR 0010). `rewardAssets.ts`: PNG propios de recompensa (hoy vacío, ver `assets/rewards/`).                                                                                                                                                                                                         |
| `config/env.ts`   | Variables `EXPO_PUBLIC_*` validadas (zod). Único sitio que lee `process.env` (ESLint). Rechaza claves `sb_secret_`.                                                                                                                                                                                                                                                         |
| `api/`            | Cliente HTTP tipado (`openapi-fetch` + `schema.d.ts` generado del OpenAPI), `ApiError` con el contrato `{code, message, details}`, reintento único tras 401, timeout de 15 s (`API_TIMEOUT_MS`), `QueryClient` (sin reintentos en 4xx, NetInfo y AppState) y `failedWithoutData` (un refresco fallido con datos no sustituye la pantalla).                                  |
| `hooks/`          | Hooks genéricos (`useReduceMotion`, `useCountdown`, `useDebouncedValue`).                                                                                                                                                                                                                                                                                                   |
| `util/`           | Utilidades puras (`formatNumber` es-ES con miles en 4 cifras, `pluralize`, `formatWeekday`).                                                                                                                                                                                                                                                                                |

## Reglas que se comprueban automáticamente

- ESLint prohíbe colores hex fuera de `theme/tokens.ts` y el literal «NEMEA» fuera de `brand.ts`.
- `tokens.test.ts` verifica el contraste WCAG de la paleta y que los tokens coinciden con la skill.
- `logoPaths.test.ts` verifica que los logos coinciden con los SVG maestros.

## Convenciones de componentes

- Solo tokens; nada de tamaños o colores sueltos.
- Todo lo pulsable con `accessibilityRole` y etiqueta; área táctil ≥ 44 (usa `hitSlop` si la pieza
  visual es menor).
- Iconos solo con `AppIcon` y nombres del registro `icons/registry.ts` (Phosphor, ADR 0010):
  funcionales en trazo, estados rellenos, recompensas en duotono dentro de un contenedor teñido
  (`StatBadge`, `StatTile`, `RewardIcon`). Nunca importes `phosphor-react-native` en una pantalla.
  Un color, un significado: `ranking` para ranking/Liga, `coins` solo monedas.
- Animaciones respetan `useReduceMotion`.
- Test colocado junto al componente (`*.test.tsx`) con render, accesibilidad e interacción.
