# Feature `auth` · Autenticación (Supabase Auth)

**Responsabilidad:** registro, verificación de email, login, recuperación de contraseña y
sesión. Supabase se usa **solo para Auth**: todos los datos van por nuestra API.

| Archivo                   | Papel                                                                                                                |
| ------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `supabase.ts`             | Cliente de Supabase (clave publicable, sesión en SecureStore, PKCE).                                                 |
| `secureSessionStorage.ts` | Adaptador que trocea la sesión en expo-secure-store (límite ~2048 B por valor).                                      |
| `authService.ts`          | Operaciones (signUp, verifyOtp, login, reset…) con errores traducidos a `AuthFailure`.                               |
| `authSync.ts`             | Refleja los eventos de Auth en el store, registra el token en el cliente HTTP y gestiona el refresco según AppState. |
| `sessionStore.ts`         | Estado local de la sesión (Zustand): `loading` / `signedOut` / `signedIn` + `recovering`.                            |
| `pendingRegistration.ts`  | Fecha de nacimiento y consentimientos del registro, solo en memoria, hasta crear el perfil.                          |

**Decisiones**

- Verificación de email y recuperación por **código de 6 dígitos** (`verifyOtp`); el enlace
  `nemea://auth/callback?token_hash=…` queda como respaldo (`handleAuthCallback`).
- Mensajes genéricos: registro y recuperación responden igual exista o no el email.
- La fecha de nacimiento no se guarda en el dispositivo; la API valida la edad.
- Durante la recuperación hay sesión temporal: `recovering` mantiene al usuario en `(auth)`
  hasta que fija la contraseña nueva.

**Dependencias:** `@/shared/config/env`, `@/shared/api/client` (registra `configureApiAuth`).

## Pantallas y apoyo (Bloque 3, Fase 1)

- `screens/`: bienvenida (onboarding de 3 pasos), registro, verificación del email, login,
  recuperación, nueva contraseña y enlace de respaldo (`AuthCallbackScreen`).
- `components/`: `BirthDateField` (DD/MM/AAAA), `FormTextField` (react-hook-form) y
  `LegalConsentLabel` (enlaces a Términos y Privacidad).
- `policy.ts`: espejo **solo de UX** de las reglas de la API (edad mínima, versión de términos,
  formato de username, plazo de cambio). La API es la autoridad.
- `validation.ts`: esquemas zod de los formularios. `messages.ts`: textos por cada `AuthFailure`.
- `deviceFlags.ts`: marca «onboarding visto» (no sensible y tolerante a fallos).
- `secureSessionStorage.ts` es tolerante a fallos del llavero: si leer falla se trata como «sin
  sesión», para que la app nunca se quede bloqueada en el splash.
