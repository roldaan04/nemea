# ADR 0005 · Vídeo de los intentos y validación por revisores

- **Estado:** aceptado (con decisiones de producto **provisionales**, marcadas abajo)
- **Fecha:** 2026-12-02
- **Fase:** 4 (vídeo y validación)

## Contexto

Hasta la Fase 3 el resultado de un intento era autodeclarado. La Fase 4 exige grabar el intento
desde la cámara, subirlo a un Storage privado y que una persona lo valide antes de que cuente.
Las reglas de producto implicadas son R9 y la validación de `nemea-producto`; las dudas, #11, #12,
#13 y #16 de decisiones-pendientes. El usuario pidió ejecutar la fase sin consultar el plan: las
decisiones de producto que no estaban tomadas se resuelven aquí de forma **provisional y
reversible**, y quedan señaladas en decisiones-pendientes.

## Decisiones

### 1. Subida directa a un bucket privado, nunca a través de la API
- Bucket **privado** `attempt-videos` (configurable: `ATTEMPT_VIDEOS_BUCKET`).
- La ruta de cada vídeo es `{user_id}/{attempt_id}.mp4|mov`: plana por usuario, para poder borrarlo
  todo al borrar la cuenta.
- La API firma una URL de subida (`POST /attempts/{id}/video-upload`) para esa ruta, solo si el
  intento está en curso y la participación abierta. La URL permite sobrescribir, así que la subida
  se puede reintentar.
- El móvil sube el archivo en bruto con `PUT` nativo (`expo-file-system` `File#upload`), con
  progreso y sin cargarlo en la memoria de JS. Los archivos grandes nunca pasan por FastAPI.
- La clave secreta de Supabase vive solo en la API (`app.core.supabase_storage`) y nunca se
  registra.

### 2. Confirmación verificada en Storage
`POST /attempts/{id}/result` exige el vídeo. La API comprueba en Storage que existe en la ruta del
intento, que su tamaño no supera `ATTEMPT_VIDEO_MAX_BYTES` (50 MB por defecto, el límite por archivo
del plan gratuito) y que su tipo es el declarado (`video/mp4` o `video/quicktime`). Después:

- el intento pasa a `submitted` con validación `pending`;
- `best_result` no cambia.

**Límite conocido:** Storage no mide la duración. La declara la app (de 1 s a 10 min 30 s) y la
confirma el revisor al ver el vídeo.

### 3. Grabación en el móvil
- **Sin audio** (`mute`): no se pide permiso de micrófono, por privacidad, y la validación no lo
  necesita.
- **720p a unos 600 kbit/s**, con estos topes: tiempo fijo del reto + 10 s (o 10 min como máximo) y
  48 MB.
- **Una sola grabación por intento** (antitrampas): tras parar, solo queda enviar o abandonar.
- La grabación pendiente se guarda en memoria (Zustand) para reintentar la subida. Si la app se
  cierra, se pierde y el intento solo se puede abandonar.

### 4. Validación: personal en la BD, decisión definitiva
- El personal está en la tabla `staff_members` (`validator` o `admin`), gestionada con
  `app.scripts.review grant|revoke`, no en los claims del token. Así se puede auditar y revocar al
  instante.
- **Endpoints** `/admin/attempts`:
  - la cola, FIFO, con enlace de descarga firmado de 10 min y solo el username del autor;
  - `validate`, con un valor corregido opcional;
  - `reject`, con un motivo (3–300 caracteres) que ve el usuario.
- **Herramienta de terminal equivalente**, hasta que exista el panel de administración (Fase 9).
- **Nadie revisa sus propios intentos.**
- **La decisión es definitiva:** `pending` → `validated` | `rejected`. Repetirla es idempotente;
  cambiarla responde 409. Un CHECK de la BD garantiza la coherencia de los campos.
- **R9:** `best_result` = mejor `validated_value`, recalculado en la misma transacción que valida.
  El valor que acepta el revisor es el que cuenta; el declarado se conserva para auditoría.
- **Orden de bloqueo:** el cerrojo del **autor** del intento primero (ADR 0004 §7). Hay un test
  con dos revisores decidiendo a la vez.

### 5. Borrado de cuenta (RGPD)
`DELETE /me` borra todo `{user_id}/` en Storage (incluidas subidas nunca confirmadas) antes de
borrar el usuario de Auth y confirmar. Si Storage falla, se deshace la transacción (503) y se puede
reintentar. Participaciones, intentos y rol de revisor se borran en cascada.

### 6. Decisiones de producto provisionales (revisables)
| Duda | Decisión provisional | Por qué |
|---|---|---|
| #11 Quién valida | Revisión manual por personal; sin detección automática | Lo mínimo fiable; la automática es una aspiración futura |
| #12 Plazo de validación | Sin plazo; se puede validar tras acabar la semana o la temporada | No penalizar al usuario por la cola. El impacto en rankings cerrados se decide en la Fase 5 |
| #12 Qué ve el usuario | «Pendiente de validar», «Validado» (valor aceptado) o «Rechazado: motivo» | Transparencia; el motivo explica qué corregir |
| #13 Retención | Mientras exista la cuenta; los rechazados también (posibles reclamaciones) | Sencillo; se borra todo al borrar la cuenta. El plazo definitivo, con asesoría legal |
| #13 Quién ve los vídeos | Solo el personal revisor, con enlaces de 10 min | Mínimo acceso. Compartir con amigos sería una fase posterior, con consentimiento |
| Reintentos de grabación | Una grabación por intento | Que «el intento cuenta» tenga sentido |

## Consecuencias
- **Positivas:**
  - ningún resultado cuenta sin una persona que lo haya visto;
  - el vídeo nunca pasa por la API ni es público;
  - el borrado de cuenta también limpia Storage;
  - las decisiones son auditables (quién validó, cuándo y con qué valor).
- **Riesgos y deuda:**
  - **Tamaño:** 50 MB y 600 kbit/s dan unos 10 min a 720p con calidad modesta. Para más calidad
    o duración: plan Pro de Supabase y subida reanudable (TUS).
  - **Duración no verificada en servidor:** la confirma el revisor; sin ffprobe en la API (YAGNI).
  - **Sin panel de administración:** la revisión es por API o terminal hasta la Fase 9.
  - **Grabación perdida:** si la app se cierra antes de enviar, la grabación se pierde y el
    intento solo se puede abandonar.
  - **Legal:** la base legal del tratamiento de vídeos y el aviso de salud (#16, #23) siguen
    pendientes **antes de abrir la Liga a usuarios reales**.
  - **Bucket por configurar:** hay que crear el bucket privado y su límite de tamaño en el panel
    (paso manual).
