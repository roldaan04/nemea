# `src/navigation` · Composición de la app

Pegamento a nivel de app (puede usar varias features; las features no lo importan).

- `appGate.ts`: estado de navegación (`loading` · `signedOut` · `needsProfile` · `ready` ·
  `error`) a partir de la sesión y de `GET /me`. Función pura `resolveGate` con tests.
- `AppRoot.tsx`: proveedores (TanStack Query, sincronización de Auth) y `Stack.Protected` por
  estado, con `redirectTo` a la entrada válida (`/welcome`, `/create-profile` o `/`).
- `LoadingSplash.tsx`, `ConfigErrorScreen.tsx`: splash mientras se restaura la sesión y
  pantalla de configuración incompleta (variables `EXPO_PUBLIC_*`).
