# ADR 0002 · Autenticación, perfil y borrado de cuenta

- **Estado:** aceptado
- **Fecha:** 2026-11-05
- **Fase:** 1 (identidad y perfil)

## Contexto

NEMEA usa Supabase **solo para Auth** (la Data API está desactivada). Todos los datos pasan por
nuestra API FastAPI, contra PostgreSQL gestionado únicamente por Alembic. Hay que decidir:

- cómo valida la API la identidad;
- cómo nace el perfil tras el registro;
- cómo se verifica el email desde una app móvil;
- cómo se guarda la sesión en el dispositivo;
- cómo se borra una cuenta cumpliendo el RGPD;
- dónde viven los datos en producción.

## Decisiones

### 1. Validación de tokens en la API: JWKS, sin secreto compartido
- Supabase firma los access tokens con claves **asimétricas** publicadas en
  `{SUPABASE_URL}/auth/v1/.well-known/jwks.json`.
- La API acepta **solo ES256 y RS256**. Rechaza HS256 y `none` aunque el `kid` exista, y también
  que el algoritmo de la cabecera no coincida con el de la clave.
- **Claims comprobados:**
  - `iss` = `{SUPABASE_URL}/auth/v1`;
  - `aud` = `authenticated`;
  - `exp` e `iat`, con 30 s de margen para diferencias de reloj;
  - `sub` debe ser un UUID;
  - `role` debe ser `authenticated` y no se aceptan usuarios anónimos.
- **Caché del JWKS:** 10 minutos como máximo, lo mismo que cachea el edge de Supabase, que pide
  no cachearlo más para no romper la rotación de claves.
  - Un `kid` desconocido provoca una nueva descarga, como mucho cada 30 s, para que un token
    inventado no pueda forzar peticiones continuas a Supabase.
  - Si el JWKS no se puede descargar, la API sigue usando las claves en caché y no reintenta
    hasta pasados 30 s. La descarga la hace un solo hilo, fuera del lock de estado: las
    peticiones con claves en caché no esperan (auditoría I2).
  - Solo si no hay ninguna clave (arranque con Supabase caído), la API responde 503
    `auth_unavailable`.
  - Contrapartida: durante una caída se aceptan tokens de una clave que Supabase haya retirado
    en ese intervalo. Sigue comprobándose su firma y `exp` (como mucho 15 min).
- La clave secreta (`sb_secret_…`) **no es un JWT**: se usa solo en la API, en la cabecera
  `apikey`, y únicamente para la API de administración (borrado de usuarios).

### 2. Creación del perfil: `POST /me/profile` explícito e idempotente
- **Alternativas descartadas:**
  - **Trigger sobre `auth.users`:** no existe en el Postgres local ni en tests, y se saltaría a
    Alembic.
  - **Webhook de Auth:** obliga a exponer la API a internet ya y añade un flujo asíncrono.
- La app llama a `POST /me/profile` tras verificar el email. El endpoint es **idempotente**:
  - mismo username → 200 con el perfil existente;
  - otro username → 409.
- La API valida **edad mínima (14) y términos**. La fecha de nacimiento nunca se devuelve ni se
  edita. Las fechas de consentimiento las pone el servidor.
- Todas las rutas operan sobre `/me`: ningún endpoint acepta el id de otro usuario.

### 3. Verificación de email y recuperación: código de 6 dígitos
- Con PKCE, el enlace de confirmación solo funciona en el **mismo dispositivo** que inició el
  registro.
- Muchos clientes de correo no hacen pulsables los esquemas `nemea://` y `exp://`.
- Por eso la vía principal es el **código** (`{{ .Token }}` en la plantilla y `verifyOtp` en la
  app). El enlace `nemea://auth/callback?token_hash=…` queda como respaldo.
- Funciona igual en Expo Go y en builds, y desde cualquier dispositivo.

### 4. Sesión en el dispositivo: expo-secure-store troceado
- **Restricción:** SecureStore admite unos 2048 bytes por valor y una sesión los supera.
- **Alternativa descartada:** la guía de Supabase cifra con `aes-js` (sin mantenimiento desde
  2018, cifrado sin autenticación) y guarda el resultado en AsyncStorage.
- **Decisión:** la sesión se trocea en varias entradas de SecureStore, con
  `AFTER_FIRST_UNLOCK_THIS_DEVICE_ONLY`.
- **Tolerante a fallos:** si el llavero no se puede leer, se trata como «sin sesión» (la app nunca
  se queda en el splash).

### 5. Borrado de cuenta (`DELETE /me`)
1. En una transacción, con un **lock consultivo por usuario** (`pg_advisory_xact_lock`, el mismo
   que toma `POST /me/profile`): se inserta una **lápida** (`account_deletions`, solo el UUID) y
   se borra el perfil.
2. Antes de confirmar, se borra el usuario en Supabase Auth (un 404 cuenta como éxito, así que la
   operación es idempotente).
3. Si Supabase falla, se deshace todo (503) y el usuario puede reintentar.

**Qué se garantiza:**
- Una creación de perfil simultánea al borrado espera al lock y después ve la lápida (410). No
  puede quedar un perfil de una cuenta borrada por esa carrera (test de concurrencia, auditoría
  I1).
- Si Supabase falla, no se borra nada.
- Repetir el borrado es seguro: lápida y perfil se comprueban antes de tocarlos y Supabase trata
  el 404 como éxito.

**Qué NO se garantiza (no hay transacción distribuida entre la BD y Supabase):**
- Si Supabase borra el usuario y luego falla el `COMMIT` de la BD (conexión caída, por ejemplo),
  el usuario de Auth ya no existe pero el perfil sigue en la BD.
  - La API registra `account_deletion_incomplete` con el `user_id` y responde 500.
  - Mientras el access token siga vigente (máx. 15 min), un reintento de la app completa el
    borrado.
  - Pasado ese plazo, el perfil queda huérfano hasta una limpieza manual o un job futuro que
    busque perfiles sin usuario en Auth. Es un caso raro, pero hay que vigilar ese evento en los
    logs.
  - **Username de un perfil huérfano (2026-12-03):** pasa lo mismo si el usuario se borra desde
    el panel de Supabase, que no avisa a la API. Para que el nombre no quede bloqueado para
    siempre, cuando un username está ocupado la API pregunta a Supabase Auth
    (`GET /auth/v1/admin/users/{id}`) si su dueño existe. Solo si Supabase responde 404 con
    `error_code = user_not_found`, la disponibilidad lo da por libre y, al crear el perfil o
    cambiar el username, el perfil huérfano se borra como una cuenta (lápida, perfil en cascada,
    libro anonimizado y vídeos) en la misma transacción. Cualquier otra respuesta o un fallo de
    red cuenta como «existe»: nunca se borran datos por una duda.
- Alternativa no adoptada: confirmar primero en la BD y borrar después en Supabase. Si Supabase
  fallara, quedaría el usuario de Auth sin perfil, recuperable reintentando, y los datos
  personales ya borrados. Contradice la decisión «si Supabase falla, no se borra nada»; si se
  quisiera cambiar, sería una decisión de producto.

- **Por qué la lápida:** borrar el usuario de Auth revoca los refresh tokens, pero **no** el
  access token ya emitido. La lápida impide que ese token recree el perfil.
- **Mitigación adicional:** caducidad del access token de 15 min (configurada en el panel).
- **Futuro:** cada módulo con datos del usuario (participaciones, vídeos, ledger) añadirá su
  borrado o anonimización. El ledger es inmutable, así que **se anonimiza** en lugar de borrarse.

### 6. Datos en producción (provisional)
- Postgres del proyecto Supabase, esquema `public`, gestionado solo por Alembic.
- **Sin FK de `profiles.id` a `auth.users`:** no existe en local ni en tests, y acoplaría las
  migraciones al esquema interno de Supabase. La relación la mantiene la API.

### 7. Limitación de peticiones: en memoria (DEUDA TÉCNICA)
- Ventana fija por usuario y endpoint (crear y editar perfil, disponibilidad de username,
  borrado). Responde 429 con `Retry-After`.
- **Solo es correcto con UNA instancia de la API.** Con varias réplicas, cada una contaría por
  separado. **Antes de escalar horizontalmente**, hay que mover el contador a un almacén
  compartido (Redis o la propia BD).
- Los límites de registro, login y envío de correos los aplica Supabase Auth (panel).

### 8. Contrato tipado entre API y móvil
- La API exporta `openapi.json` (versionado); el móvil genera `schema.d.ts` con
  `openapi-typescript` y usa `openapi-fetch`.
- **Guardas en CI:** tests de la API que detectan si el OpenAPI está desfasado, y CI móvil que
  detecta si los tipos generados no coinciden.
- `openapi-typescript` 7.13 no admite TypeScript 6, así que se ejecuta aislado con `npx` y versión
  fijada.

### 9. Seguridad del bundle
- La app solo lee variables `EXPO_PUBLIC_*`, validadas al arrancar, y **rechaza una clave
  `sb_secret_`**.
- CI exporta el bundle sin bytecode y falla si encuentra una clave secreta completa o nombres de
  variables del backend.

## Consecuencias
- **Positivas:**
  - identidad verificada criptográficamente sin compartir secretos;
  - perfil y reglas de edad y consentimiento en un solo sitio (la API);
  - flujo de email robusto en móvil;
  - borrado completo y reintentable;
  - contrato tipado de extremo a extremo.
- **Riesgos y deuda:**
  - limitador de instancia única;
  - ventana residual de un access token tras el borrado (como mucho 15 min);
  - cuentas de Auth de menores que se salten la app (no pueden crear perfil, pero la cuenta de
    Auth existe): limpieza futura;
  - validación real contra el JWKS y la API de administración de Supabase, pendiente de la prueba
    manual guiada.
