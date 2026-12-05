# Feature `profile` · Perfil propio

**Responsabilidad:** leer, crear, editar y borrar el perfil propio contra la API (`/me`,
`/me/profile`, disponibilidad de username) con TanStack Query.

- `api.ts`: hooks `useMe`, `useCreateProfile`, `useUpdateProfile`, `useDeleteAccount`,
  `useUsernameAvailability`. Tipos generados del OpenAPI (`@/shared/api/schema`).
- `GET /me` → 404 `profile_not_found` es un estado válido (perfil por crear), no un error:
  no se reintenta y la navegación lleva a «Crea tu perfil».

**Reglas (las aplica la API; la app solo las refleja):** edad mínima 14, username único,
cambio de username una vez cada 30 días, `birth_date` nunca se devuelve ni se edita.

## Pantallas

- `screens/CreateProfileScreen.tsx`: tras verificar el email. Pide fecha y términos de nuevo si
  se perdieron los datos del registro (solo estaban en memoria).
- `screens/ProfileScreen.tsx`: identidad, textos legales, cerrar sesión y eliminar cuenta con
  doble confirmación.
- `screens/EditProfileScreen.tsx`: PATCH solo con los campos cambiados; username bloqueado
  mientras dure el plazo, con la fecha en la que se podrá cambiar.
- `components/UsernameField.tsx`: disponibilidad en vivo con espera de 400 ms.
- `components/MySeasonSection.tsx`: «Tus puntos del mes» (ADR 0011): total, puesto y de dónde
  sale cada punto (`ScoreBreakdown`, abre el reto), con «Ver mis retos» (`/challenges?tab=mine`).
