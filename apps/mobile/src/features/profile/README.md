# Feature `profile` · Perfil propio

**Responsabilidad:** leer, crear, editar y borrar el perfil propio contra la API (`/me`,
`/me/profile`, disponibilidad de username) con TanStack Query.

- `api.ts`: hooks `useMe`, `useCreateProfile`, `useUpdateProfile`, `useDeleteAccount`,
  `useUsernameAvailability`. Tipos generados del OpenAPI (`@/shared/api/schema`).
- `GET /me` → 404 `profile_not_found` es un estado válido (perfil por crear), no un error:
  no se reintenta y la navegación lleva a «Crea tu perfil».

**Reglas (las aplica la API; la app solo las refleja):** edad mínima 14, username único,
cambio de username una vez cada 30 días, `birth_date` nunca se devuelve ni se edita.
