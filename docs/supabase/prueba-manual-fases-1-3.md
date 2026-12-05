# Prueba manual con Supabase real · Fases 1, 2 y 3 (hasta el Bloque 3)

Guion para recorrer juntos antes de cerrar el Bloque 3 de la Fase 3. Usa el proyecto **de
desarrollo** de Supabase y cuentas de prueba, nunca datos reales de nadie. Ve marcando cada casilla
y apunta cualquier fallo con la hora (los logs de la API llevan `X-Request-ID`).

## 0. Preparación (la haces tú)
- [ ] **Supabase, panel del proyecto de desarrollo:**
  - [ ] SMTP propio configurado.
  - [ ] Email OTP de 6 dígitos.
  - [ ] Access token de 15 min.
  - [ ] Plantillas de `docs/supabase/plantillas-email.md` pegadas.
  - [ ] Redirect URLs `nemea://**` y `exp://**`.
- [ ] **Bucket público `challenge-media`** con las 5 fotos de `docs/brand/fotos/challenges/` en las
      rutas de `docs/brand/fotos/README.md`.
- [ ] **`apps/api/.env`** con `SUPABASE_URL` y `SUPABASE_SECRET_KEY` del proyecto de desarrollo.
- [ ] **`apps/mobile/.env`** con `EXPO_PUBLIC_SUPABASE_URL` y `EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY`.
  - [ ] **`EXPO_PUBLIC_API_URL` = IP de tu ordenador en la Wi-Fi** (por ejemplo
        `http://192.168.1.20:8000`), no `localhost`: el móvil no ve el `localhost` del ordenador.
- [ ] **Arrancar la base de datos y la API:**
  ```bash
  docker compose -f infra/docker-compose.yml up -d db
  cd apps/api && uv run alembic upgrade head && uv run python -m app.scripts.seed_challenges
  uv run uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000
  ```
- [ ] **Arrancar el móvil:** `cd apps/mobile && npx expo start` y escanear el QR con Expo Go
      (misma Wi-Fi).

## 1. Fase 1 · Identidad y perfil
- [ ] **Registro** con un email de prueba, contraseña ≥ 10 con letras y números, fecha ≥ 14 años y
      términos marcados. Llega el correo «Activa tu cuenta» con el código.
- [ ] **Menor de 14:** la app bloquea el registro antes de crear la cuenta.
- [ ] **Código incorrecto:** muestra un error claro. Con el correcto, pasa a «Crea tu perfil».
- [ ] **Crear perfil:** el username en uso o reservado (`admin_x`) se rechaza; uno válido entra en
      Inicio. Esto valida el **JWKS real** (firma, `iss`, `aud`).
- [ ] **Cerrar sesión y entrar** con email y contraseña. Una contraseña errónea muestra
      «Email o contraseña incorrectos».
- [ ] **Recuperar contraseña:** llega «Cambia tu contraseña» con su código y la nueva contraseña
      funciona.
- [ ] **Editar perfil:** cambiar el nombre visible; el username, como mucho una vez cada 30 días.
- [ ] **Sesión caducada:** tras 15 min sin uso, la app renueva el token sola, sin echarte.

## 2. Fase 2 · Catálogo
- [ ] **Inicio** muestra destacados y recomendados con **fotos reales** del bucket.
- [ ] **Retos:** las pestañas Todos, Liga y Libres filtran bien; «100 metros» aparece en Libres con
      el chip «Solo libre».
- [ ] **Detalle:** cifras, reglas, seguridad visible de entrada y pestaña Técnica.
- [ ] **Modo avión:** aparece el banner «Sin conexión» y, al volver la red, se recupera.

## 3. Fase 3 · Liga y participaciones (Bloque 3)
- [ ] **Inicio** muestra «Tus retos de Liga 0/3» y el día de reinicio («lunes»).
- [ ] **Detalle de «Triples seguidos» → «Comenzar reto»:**
  - [ ] la hoja muestra Liga y Libre, el aviso «no se puede deshacer», «Te quedan 3», el
        calentamiento y la seguridad;
  - [ ] confirmar Liga lleva a la pantalla de la participación;
  - [ ] Inicio pasa a 1/3.
- [ ] **Doble toque rápido en confirmar:** solo se crea una participación (Inicio 1/3, «Mis retos»
      con una).
- [ ] **Volver al detalle del mismo reto:** muestra «Continuar reto» y «Empezar en otra modalidad»
      (solo Libre).
- [ ] **«100 metros»:** solo Libre; Liga aparece desactivada con su motivo.
- [ ] **Usar 3 retos de Liga:** el cuarto reto muestra Liga desactivada con «Has usado tus 3 retos
      de Liga de esta semana».
- [ ] **Libre de un reto:** otra Libre del mismo reto no se ofrece mientras la primera esté abierta.
- [ ] **«Mis retos»** lista las participaciones con su estado e intentos (0/2).
- [ ] **Borrar la cuenta:** la doble confirmación funciona y la cuenta desaparece en Supabase Auth.
      Con otra cuenta nueva, Inicio vuelve a 0/3 (nada de la anterior).

## Resultado
Apunta aquí lo que falle o te chirríe (texto, contraste, flujo). Lo corrijo antes de cerrar el
Bloque 3 y de empezar el 4.

## 4. Fase 4 · Vídeo y validación (añadido el 2026-12-02)

### Preparación (la haces tú)
- [ ] **Storage → New bucket `attempt-videos`:** **privado** (sin acceso público), límite por archivo
      de 50 MB y tipos permitidos `video/mp4` y `video/quicktime`.
- [ ] **Revisor:** busca tu `user_id` (Supabase → Authentication → Users) y concédete el rol:
      `cd apps/api && uv run python -m app.scripts.review grant <tu_user_id> validator`.
- [ ] **Segunda cuenta de prueba:** hace los intentos, porque nadie valida sus propios intentos.

### Recorrido
- [ ] **Con la cuenta de prueba**, en un reto de Liga → «Empezar intento 1/2».
  - [ ] Se pide **solo** el permiso de cámara, sin micrófono.
  - [ ] Graba unos segundos y pulsa «Parar». Ya no aparece «Grabar» otra vez.
  - [ ] Escribe el resultado → «Enviar a validar». Se ve el progreso de subida y vuelve a la
        participación con «Pendiente de validar».
- [ ] **En Supabase → Storage → `attempt-videos`:** existe `{user_id}/{attempt_id}.mov` (iOS) o
      `.mp4` (Android).
- [ ] **Cola de revisión:** `uv run python -m app.scripts.review pending` lista el intento con un
      enlace que **abre el vídeo** en el navegador (caduca en 10 min).
- [ ] **Validar:** `... review validate <attempt_id> --reviewer <tu_user_id>`. En la app (tirar
      para actualizar) se ve «Validado» y el «Mejor validado».
- [ ] **Rechazar:** un segundo intento con
      `... review reject <attempt_id> --reviewer <tu_user_id> --reason "No se ve el aro"`. La app
      muestra «Rechazado: No se ve el aro».
- [ ] **Abandonar:** empezar un intento y pulsar la X → confirmar. Queda «Abandonado» y cuenta
      como gastado.
- [ ] **Subida interrumpida:** activar el modo avión tras grabar y pulsar «Enviar a validar». Sale
      el error; quitar el modo avión → «Reintentar envío» funciona sin volver a grabar.
- [ ] **Borrar la cuenta de prueba:** su carpeta desaparece del bucket.

## 5. Fase 5 · Puntos y ranking (añadido el 2026-12-03)

### Preparación
- [ ] `cd apps/api && uv run alembic upgrade head` contra la BD de Supabase (migración 0007).
- [ ] Dos cuentas de prueba (A y B) más tu cuenta de revisor.

### Recorrido
- [ ] **A** juega un reto **de Liga** y envía un intento; tú lo validas. En la participación de A
      aparecen «Puntos de Liga 120» y «Vas 1.º en este reto esta semana…».
- [ ] **B** juega el **mismo reto** en Liga con un resultado mejor; lo validas. Tras tirar para
      actualizar: B tiene 120 y A baja a 110 («Vas 2.º de 2…»).
- [ ] Un reto **Libre** validado no da puntos (no aparece «Puntos de Liga»).
- [ ] **Ranking → Mensual:** cabecera con la temporada y los días que quedan; B 1.º y A 2.º en el
      podio; tu fila (con la cuenta A) resaltada.
- [ ] **Histórico:** mismos puntos (aún solo hay una temporada). **Amigos:** «llega pronto».
- [ ] **Libro:** en Supabase → Table editor → `ledger_entries` hay +120 para B, y +120 y −10 para A.
      Intentar editar una fila desde el editor falla con «ledger_entries es inmutable».
- [ ] **Cierre:** `uv run python -m app.scripts.close_seasons` dice «No hay temporadas por cerrar»
      hasta el día 2 del mes siguiente.

## 6. Fase 6 · Economía y progresión (añadido el 2026-12-03)

### Preparación
- [ ] `cd apps/api && uv run alembic upgrade head` contra la BD de Supabase (migración 0008: crea
      los monederos de los perfiles existentes con 500 monedas).
- [ ] Reinstala dependencias del móvil (`npm install`): se añadió `expo-haptics`.

### Recorrido
- [ ] **Inicio:** la cabecera muestra «Nivel 1» y 500 monedas / 0 diamantes. Tocar los saldos abre
      el **Monedero**: movimiento «Bienvenida +500 monedas» y «Bonus de Liga 450 / 450».
- [ ] **Liga:** al confirmar un reto de Liga, la hoja dice «Entrada: N monedas del bonus de Liga…;
      tus monedas no se tocan». Tras confirmar, el monedero sigue con 500 monedas y el bonus baja.
- [ ] **Libre:** la hoja dice «Entrada: N monedas (tienes 500)». Tras confirmar, bajan las monedas.
- [ ] **Validar** un intento de Liga (`app.scripts.review`). Al volver a la app salen las
      celebraciones una a una (logros «Primer reto» y «Primer podio», «Nivel 2») con vibración. En
      la participación: «+100 XP ganada» y los diamantes. Monedero: +50 monedas de actividad semanal.
- [ ] **Perfil:** barra de nivel, logros desbloqueados en color y el resto con candado, y el récord
      del reto.
- [ ] Con **«Reducir movimiento»** activado en el sistema, la celebración aparece sin animación.
- [ ] **Récord:** valida un resultado mejor en el mismo reto (Libre) → celebración «Nuevo récord».
- [ ] **Sin monedas:** con una cuenta que no llegue al coste de un Libre, la opción aparece
      desactivada con «Necesitas N monedas y tienes M».

## 7. Fase 7 · Social y viralidad (añadido el 2026-12-03)

Necesitas **dos cuentas** (A y B), cada una en un móvil o alternando sesión en el mismo.

### Preparación
- [ ] `cd apps/api && uv run alembic upgrade head` contra la BD de Supabase (migración 0009: tablas
      sociales, avisos y tokens push).
- [ ] Reinstala dependencias del móvil (`npm install`): se añadieron `expo-clipboard`,
      `expo-device`, `expo-notifications`, `expo-sharing` y `react-native-view-shot`.

### Amigos (funciona en Expo Go)
- [ ] **A** abre la pestaña **Amigos**: tarjeta de invitación con su código («ABCD-2345»). «Copiar
      código» dice «Copiado»; «Compartir invitación» abre la hoja del sistema con el texto, el enlace
      `nemea://invite/…` y el código.
- [ ] **B** escribe `@usuario_de_A` en «Añadir por nombre de usuario» → «Solicitud enviada a @…».
      Un nombre inexistente da un error claro.
- [ ] **A** ve el distintivo en la tab Amigos y la solicitud en «Te quieren de rival» → «Aceptar».
      **B** recibe el aviso «… ha aceptado» en Actividad.
- [ ] Toca a tu amigo: perfil con nivel, puntos y récords validados; **ningún vídeo**.
- [ ] **Ranking › Amigos** muestra a los dos con sus puntos de Liga (los mismos que en Mensual).
- [ ] **Enlace:** con B sin sesión, abre `nemea://invite/<código de A>` (p. ej. desde una nota o
      `npx uri-scheme open nemea://invite/<código> --android`). Tras entrar, la app abre la
      invitación sola.
- [ ] **Quitar** y **Bloquear** piden confirmación. Bloqueado, B no puede enviar solicitud a A;
      A lo desbloquea desde «Bloqueados».

### Grupos
- [ ] **A** crea un grupo («Crear grupo», 1/3). Comparte el enlace `nemea://join/…` o el código.
- [ ] **B** abre el enlace o escribe el código en Grupos: vista previa «Creado por @… · 1 de 50
      miembros» → «Unirme al grupo». A recibe «… se ha unido».
- [ ] El ranking del grupo cambia entre Mensual e Histórico. A (dueño) ve «Nuevo código»,
      «Expulsar» y «Borrar grupo»; B solo «Compartir invitación» y «Salir del grupo».
- [ ] A regenera el código: el antiguo da «Código no válido».

### Avisos competitivos
- [ ] Con A y B amigos y B por delante en puntos, valida (`app.scripts.review`) un intento de Liga de
      A que le haga superar a B → B recibe «Te han superado» y, al tocarlo, se abre Ranking › Amigos.
- [ ] Valida un récord de A mejor que el de B en el mismo reto → B recibe «Han batido tu récord».

### Compartir resultado (R29)
- [ ] En una participación con resultado validado aparece «Compartir resultado»: vista previa de la
      tarjeta; «Compartir imagen» abre la hoja con el PNG y «Compartir texto con enlace» el texto con
      `nemea://challenges/…`. Sin resultado validado, el botón no aparece.

### Push (solo build de desarrollo, no Expo Go)
- [ ] `npm i -g eas-cli`, `eas login` y, en `apps/mobile`, `eas init` (crea el proyecto en Expo).
      Copia el id en `apps/mobile/.env` como `EAS_PROJECT_ID=…`.
- [ ] Android: crea un proyecto de Firebase, sube la clave de cuenta de servicio de FCM v1 con
      `eas credentials` (Android › Push Notifications). iOS: cuenta de Apple Developer; EAS genera la
      clave APNs.
- [ ] En `apps/mobile`: `npx expo install expo-dev-client` y `eas build:configure` (crea `eas.json`
      con el perfil `development`). Aún no están en el repo: las builds de EAS son de la Fase 9;
      si los añades, haz un commit `chore(mobile):` aparte.
- [ ] `eas build --profile development --platform android` (o `ios`), instala la build y arranca con
      `npx expo start --dev-client`.
- [ ] En Amigos › Actividad, «Activar avisos» pide el permiso. Con la app en segundo plano, una
      solicitud de amistad llega como notificación y al tocarla abre Amigos.
- [ ] Si un envío falla, `uv run python -m app.scripts.send_notifications` lo reintenta.
- [ ] Al cerrar sesión, ese móvil deja de recibir avisos de la cuenta.

## 8. Economía v2 y social (añadido el 2026-12-03, ADR 0009)

### Preparación
- [ ] `cd apps/api && uv run alembic upgrade head` contra la BD de Supabase (migración 0010: quita
      el bonus de Liga, añade el cierre semanal; lo ya ganado con la v1 cuenta como repartido).
- [ ] En el móvil no hay dependencias nuevas.

### Monedas
- [ ] **Monedero:** el bloque «Monedas semanales +450» dice cuándo llegan las próximas. El saldo
      incluye las 450 de esta semana (y las de semanas anteriores desde que creaste el perfil).
- [ ] **Liga:** la hoja dice «Entrada: N monedas (tienes M)». Tras confirmar, **las monedas bajan**.
- [ ] Con menos monedas que el coste, la opción Liga sale desactivada con «Necesitas N monedas y
      tienes M. Cada lunes recibes monedas nuevas.».

### Diamantes al cerrar la semana
- [ ] Valida un intento (`app.scripts.review`). En la participación: «+50 XP ganada», diamantes
      «—» y «Los diamantes y la XP por puesto se reparten al cerrar la semana, el martes…». El
      monedero **no** suma diamantes todavía.
- [ ] `uv run python -m app.scripts.settle_weeks` antes del martes 00:00 (Madrid) de la semana
      siguiente → «No hay semanas por cerrar.». Pasado ese momento (o en una semana ya vencida) →
      «Semana del dd/mm/aaaa cerrada: N participaciones repartidas.». Ahora sí aparecen los
      diamantes y la XP por puesto. Ejecutarlo otra vez no paga nada más.
- [ ] Los logros solo dan XP (ningún movimiento de diamantes por logro).

### Subida de nivel
- [ ] Con una cuenta que suba varios niveles a la vez (p. ej. del 1 al 3), sale **una** celebración:
      el contador pasa por «Nivel 1 → 2 → 3» con «+N XP». Con «Reducir movimiento», solo «Nivel 3».

### Amigos y grupos
- [ ] **B** envía solicitud a **A**. A toca a B en «Te quieren de rival»: se abre su perfil con «Te
      ha pedido amistad» y los botones Aceptar/Rechazar. B, en cambio, no puede ver el perfil de A
      hasta que acepte.
- [ ] En un grupo, «Invitar amigos» lista solo amigos que aún no son miembros. Al invitar, el amigo
      recibe el aviso «… te invita a su grupo»; al tocarlo, vista previa con «Unirme al grupo».
      Invitar otra vez dice «Ya tenían tu aviso con el código actual».

### Salir de un intento sin grabar (añadido el 2026-12-05)
- [ ] `uv run alembic upgrade head` (migración 0011).
- [ ] Empieza un intento y, sin pulsar «Grabar», toca la X → «¿Salir sin grabar?» → «Salir». En la
      participación sigues teniendo los mismos intentos (p. ej. «0/2») y puedes volver a empezar.
- [ ] Empieza otro, pulsa «Grabar» (la cámara arranca tras un instante) y sal con la X → «¿Abandonar
      el intento?»: el intento cuenta como gastado («Abandonado»).
- [ ] En modo avión, pulsa «Grabar»: no graba y avisa de que el intento sigue sin gastar.
