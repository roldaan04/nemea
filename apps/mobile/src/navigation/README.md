# `src/navigation` · Composición de la app

Pegamento a nivel de app (puede usar varias features; las features no lo importan).

- `appGate.ts`: estado de navegación (`loading` · `signedOut` · `needsProfile` · `ready` ·
  `error`) a partir de la sesión y de `GET /me`. Función pura `resolveGate` y hook `useAppGate`
  con tests. `error` solo si el perfil nunca llegó a cargarse: un refresco fallido con perfil
  mantiene `ready`. La pantalla de error permite reintentar y cerrar sesión.
- `AppRoot.tsx`: proveedores (TanStack Query, sincronización de Auth) y `Stack.Protected` por
  estado, con `redirectTo` a la entrada válida (`/welcome`, `/create-profile` o `/`).
- `LoadingSplash.tsx`, `ConfigErrorScreen.tsx`: splash mientras se restaura la sesión y
  pantalla de configuración incompleta (variables `EXPO_PUBLIC_*`).
- `LinkGate.tsx`: envuelve las rutas de invitación (`/join/[code]`, `/invite/[code]`), que quedan
  fuera del guard de `ready`. Sin sesión o sin perfil guarda el enlace (`features/social/pendingLink`)
  y lleva a la entrada; `PendingLinkHandler` (montado en `AppRoot`) lo reabre al estar lista la app.
  `AppRoot` monta también `PushSetup` (avisos push, Fase 7).
