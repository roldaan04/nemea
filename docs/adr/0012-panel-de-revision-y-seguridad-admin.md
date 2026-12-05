# ADR 0012 · Panel de revisión web y seguridad de `/admin`

- **Estado:** aceptado
- **Fecha:** 2026-12-05
- **Fase:** adelanto de la Fase 9 (admin web), sobre la validación de la Fase 4 (ADR 0005)

## Contexto

La validación de intentos se hacía desde la terminal (`app.scripts.review`), lo que no escala ni
permite ver bien los vídeos. Validar decide puntos, diamantes y XP: una cuenta de revisor
comprometida puede alterar el ranking. El usuario pidió explícitamente «una buena seguridad en el
apartado de admin».

## Decisión

### API (`/admin/*`)
1. **Capas en orden fijo:** token de Supabase válido → límite de peticiones → rol de staff →
   segundo factor.
   - El rol va antes que el 2FA: alguien ajeno solo recibe `403 staff_only` y no averigua nada.
   - **2FA obligatorio:** el token debe llevar `aal: "aal2"` (TOTP verificado en la sesión). Si
     no, `403 mfa_required`. `ADMIN_REQUIRE_MFA` solo puede ser `false` en local o test; en
     staging y producción la API no arranca.
2. **Límites:** 240 peticiones/min por usuario en todo `/admin`, 60/min en validar y rechazar.
   El limitador es en memoria (una instancia); hay que compartirlo antes de escalar.
3. **Sin caché:** `Cache-Control: no-store` y `Pragma: no-cache` en todas las respuestas, que
   llevan enlaces firmados y datos de terceros.
4. **CORS estricto:** se rechaza `*` y cualquier origen que no sea `https://` o
   `http://localhost`.
5. **Auditoría inmutable** (`admin_audit_log`, migración 0012):
   - Acciones: `attempt_validated`, `attempt_rejected`, `queue_viewed` (qué intentos con vídeo
     firmado se mostraron), `staff_granted` y `staff_revoked` (la CLI no tiene actor).
   - Solo ids y cifras (valor declarado, aceptado, si se corrigió). Nunca motivos ni textos
     personales.
   - Un trigger impide `UPDATE` y `DELETE`. La única excepción es poner a `NULL`
     `actor_id`/`target_user_id` cuando se borra una cuenta (FK `SET NULL`).
6. **La cola excluye los intentos propios** (además del `403 cannot_review_own_attempt`).
7. Endpoints nuevos: `GET /admin/me` (perfil y rol), `GET /admin/reviews` (historial: el propio
   para `validator`, todo para `admin`) y filtros `mode` y `challenge_id` en la cola, con
   `total_pending`. Todo es aditivo: la app móvil no usa `/admin`.

### Web (`apps/admin`, Vite + React)
- **Sesión:** Supabase Auth con PKCE.
  - La sesión vive en `sessionStorage` y se pierde al cerrar la pestaña.
  - No se leen tokens de la URL.
  - Cerrar sesión es local: no expulsa al revisor de la app móvil.
  - La sesión se cierra tras 15 min sin actividad (configurable de 1 a 120).
- **Flujo:** contraseña → alta del TOTP (QR y clave) la primera vez, o verificación del código
  en cada inicio. Después, `GET /admin/me` confirma el rol. Un 401 o `staff_only` cierra la
  sesión; `mfa_required` vuelve a pedir el código.
- **Token solo en `Authorization`**, nunca en cookies ni en la URL, así que no hay superficie de
  CSRF. Cada petición tiene un tiempo máximo de 15 s.
- **CSP estricta** generada en `security-headers.ts`:
  - Política: `default-src 'none'`, scripts y estilos solo `'self'`, `media-src` solo el origen
    de Supabase, `connect-src` solo la API y Supabase, y `frame-ancestors 'none'`.
  - Otras cabeceras: HSTS, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` y
    `X-Robots-Tag: noindex`.
  - El build emite `_headers` y `vite preview` usa la misma política. En desarrollo la CSP es
    más laxa por el HMR.
- **Vídeo:** solo se reproduce si la URL es `https` y del origen de Supabase configurado, con
  `controlsList="nodownload"`, sin picture-in-picture y sin menú contextual. Sin vídeo válido no
  se puede validar.
- **Configuración validada al arrancar:** se rechazan claves `sb_secret_…` o con forma de JWT,
  y se exige `sb_publishable_…`. CI comprueba que el bundle no lleva secretos.
- **Higiene de código:**
  - ESLint prohíbe `dangerouslySetInnerHTML`, `innerHTML`, `eval`, colores literales e
    `import.meta.env` fuera de `src/config/env.ts`.
  - Los tokens de diseño son una copia idéntica de los del móvil (un test lo comprueba) y se
    exponen como variables CSS.

## Alternativas descartadas

- **Seguir solo con la CLI:** exige acceso al servidor y no permite revisar vídeo con criterio.
- **Rutas admin dentro de la app móvil:** mezcla superficies y obliga a publicar en tiendas para
  cambiar el panel.
- **Cookies `httpOnly` con un BFF:** más superficie (CSRF, servidor extra) para un panel interno
  pequeño. `sessionStorage` + CSP estricta + sesiones cortas es suficiente por ahora.
- **IP allowlist:** frágil con revisores remotos. Se puede añadir en el host del despliegue si
  hace falta.

## Consecuencias

- Hay que **activar MFA TOTP en Supabase** (Authentication → Multi-Factor) y aplicar la migración
  0012 antes de usar el panel. Sin 2FA, un revisor no puede operar ni por la API.
- Dar o quitar roles sigue siendo solo por CLI (con acceso al servidor) y queda auditado.
- Deuda: el limitador en memoria y la falta de un tope propio a la vida del token (#28).
