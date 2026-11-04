# NEMEA · App móvil

Expo SDK 58 · React Native 0.88 · React 19.3 · TypeScript 6 strict · Expo Router (`js-tabs`).

## Arranque

```bash
npm install
npx expo start          # escanea el QR con Expo Go (móvil y PC en la misma Wi-Fi)
```

- Expo Go solo soporta el **último SDK**: si la app de tu móvil pide actualizar, actualízala.
- Expo Go **no muestra el icono ni el splash propios**; para verlos hace falta un build de
  preview (`npx eas-cli@latest build --profile preview`).
- Si el móvil no conecta con el servidor de desarrollo, usa `npx expo start --tunnel`.

## Scripts

| Script                         | Qué hace                                         |
| ------------------------------ | ------------------------------------------------ |
| `npm run lint`                 | ESLint (sin warnings) + Prettier `--check`       |
| `npm run typecheck`            | `tsc --noEmit`                                   |
| `npm test` / `npm run test:ci` | Jest + React Native Testing Library              |
| `npm run format`               | Prettier + ESLint `--fix`                        |
| `npm run doctor`               | `expo-doctor` (versiones compatibles con el SDK) |

Instala librerías de Expo/RN con `npx expo install <paquete>`, no con `npm install`.

## Estructura

```
app/                    rutas (Expo Router): solo composición, sin fetch ni lógica
  _layout.tsx           fuentes + splash + tema de navegación
  (tabs)/               Inicio · Retos · Ranking · Amigos · Perfil
src/
  features/<dominio>/   home, challenges, league, wallet (cada una con README)
  shared/               theme (tokens), brand.ts, components, hooks, util (ver su README)
  types/                tipos de entorno Expo versionados
assets/brand/           subconjunto del pack de logos (ver su README)
assets/demo/            fotos de demostración con licencia (solo Fase 0)
app.config.ts           nombre, ids, icono y splash desde brand.ts + tokens.ts
```

## Reglas que el tooling hace cumplir

- Ningún color hex fuera de `src/shared/theme/tokens.ts` y ningún «NEMEA» literal fuera de
  `src/shared/brand.ts` (ESLint).
- `tokens.ts` idéntico a `.claude/skills/nemea-design/assets/tokens.ts` y contraste WCAG de la
  paleta (tests).
- Jest corre en `Europe/Madrid` para que las fechas sean deterministas.
