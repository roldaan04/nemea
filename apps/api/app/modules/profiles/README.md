# Módulo `profiles` · Identidad y perfil

**Responsabilidad:** perfil público del usuario (username, nombre visible, avatar) y sus datos
privados de registro (fecha de nacimiento, consentimientos). Crear, leer, editar, comprobar
disponibilidad de username y borrar la cuenta.

| Archivo | Papel |
|---|---|
| `router.py` | Endpoints sobre `/me` (nunca acepta el id de otro usuario) y disponibilidad de username. |
| `service.py` | Casos de uso; traduce violaciones de constraint (carreras) a errores de dominio. |
| `policy.py` | Reglas puras y valores de política: edad mínima, términos vigentes, formato y plazo de username. |
| `reserved.py` | Términos reservados de username y nombre visible (depende de la marca). |
| `models.py` | `Profile` y `AccountDeletion` (lápida). |
| `schemas.py` | Contratos de entrada/salida (`extra="forbid"`). |
| `errors.py` | Errores de dominio (`username_taken`, `age_requirement_not_met`…). |

## Entidades
- **`profiles`**: `id` = `sub` de Supabase Auth (sin FK a `auth.users`, ADR 0002). Username en
  minúsculas, único (índice) y con CHECK de formato.
- **`account_deletions`**: UUID de cuentas borradas. Impide que un access token aún vigente
  recree el perfil tras el borrado.

## Reglas que aplica
- Edad mínima 14 años, calculada en la API con la fecha de hoy en la zona de negocio
  (decisiones-pendientes #15: decidido, pendiente de revisión legal).
- `birth_date` **nunca** se devuelve ni se edita (correcciones por soporte).
- Términos: la app envía la versión que mostró; debe ser `CURRENT_TERMS_VERSION` y estar
  aceptada. `terms_accepted_at` y `marketing_opt_in_updated_at` los pone el servidor (RGPD).
- Username: 3–20 caracteres `[a-z0-9_.]`, sin punto al inicio/final ni `..`; reservados por
  coincidencia exacta o como segmento inicial/final (`admin_x` sí bloqueado, `administrativo`
  no). Cambio permitido una vez cada 30 días (crear el perfil no cuenta).
- Nombre visible: 1–30 caracteres sin invisibles ni de control; no puede usar `nemea`, `admin` ni
  `soporte` como palabra completa, sin distinguir mayúsculas ni tildes (`display_name_reserved`).
  Los emojis compuestos con ZWJ (👨‍👩‍👧) se rechazan por el filtro de invisibles (decidido así).
- `POST /me/profile` es idempotente; `DELETE /me` también.

## Borrado de cuenta
Lápida + borrado del perfil en una transacción con un lock consultivo por usuario (el mismo que
toma la creación del perfil); antes de confirmarla se borra el usuario en Supabase Auth. Si
Supabase falla, se deshace todo (503) y el usuario puede reintentar. Qué se garantiza y qué no
(fallo del commit tras borrar en Supabase): ADR 0002 §5.
Fase 7: antes de borrar el perfil, sus grupos pasan al miembro más antiguo (o se borran si se
quedan vacíos, `social.groups.hand_over_owned_groups`); amistades, bloqueos, invitaciones, avisos
y dispositivos caen en cascada (de los avisos que provocó a otros solo se pierde el autor).
Cada módulo futuro con datos del usuario debe añadir aquí su borrado o anonimización.

## Usernames de perfiles huérfanos
Si el usuario se borró en Supabase Auth sin pasar por `DELETE /me` (panel de Supabase o borrado a
medias), su perfil queda huérfano. Cuando alguien pide su username, la API confirma con Supabase
que el dueño ya no existe (solo con `user_not_found`): la disponibilidad lo da por libre, y crear el
perfil o cambiar el username borra el huérfano como una cuenta. Ante cualquier duda, el nombre
sigue ocupado. ADR 0002 §5.

## Dependencias
`app.core.auth` (usuario autenticado), `app.core.supabase_admin`, `app.core.rate_limit`.
