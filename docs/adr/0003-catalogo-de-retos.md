# ADR 0003 · Catálogo de retos: contenido, imágenes y compatibilidad

- **Estado:** aceptado
- **Fecha:** 2026-11-06
- **Fase:** 2 (catálogo)

## Contexto

La Fase 2 pasa el catálogo de datos de demostración a la API. Hay que decidir:

- cómo se modela un reto que aún no está definido;
- de dónde sale el contenido;
- cómo se pagina y filtra el catálogo;
- dónde viven las imágenes;
- cómo evolucionar el contrato sin romper apps ya instaladas;
- qué pasa cuando cambie un reto que ya está en juego (Fase 3).

## Decisiones

### 1. Borradores incompletos, publicados completos (garantía en la BD)
- Los campos de contenido y competitivos son opcionales, así que un reto puede existir como
  `draft` con solo slug y título. Así entra «Precisión» sin inventar su métrica.
- El CHECK `published_complete` exige que todo reto `published` o `archived` tenga todos sus campos.
  Incluye calentamiento y seguridad no vacíos, de modo que un reto sin condiciones de seguridad no
  se puede publicar.
- La API solo expone retos `published`. Un borrador responde 404, igual que un id inexistente.
- `slug` es el identificador público estable, pensado para los enlaces profundos de la Fase 7. El
  `id` (UUID) es la clave para las relaciones.

### 2. Contenido versionado en git y sincronizado por slug
- `seed_data.py` es la fuente de verdad del catálogo.
  - `app.scripts.seed_challenges` hace un upsert idempotente por slug:
    `INSERT … ON CONFLICT DO UPDATE … WHERE … IS DISTINCT FROM`.
  - No borra retos. Para retirar uno se marca `archived`.
- **Alternativa descartada: migración de datos en Alembic.** Cada corrección de texto exigiría una
  migración, y el contenido cambia mucho más que el esquema.
- El seed escribe en la BD de la API: Postgres de Docker en desarrollo; no es Supabase. En
  producción se ejecuta tras las migraciones hasta que exista el panel de administración.

### 3. Paginación con cursor opaco ligado al filtro
- Keyset por `(sort_order, id)`. El cursor va en base64url, versionado (`v`), y lleva el valor de
  `league_eligible` con el que se creó.
- Reutilizarlo con otro filtro responde 422 `invalid_cursor`. El móvil, ante ese error, reinicia el
  listado.
- No se firma: manipularlo solo permitiría paginar el catálogo público desde otro punto. Aun así se
  valida estrictamente (tipos, rango de `sort_order`, versión y longitud).
- Al ser opaco, se puede cambiar el formato sin romper clientes.

### 4. Destacados y recomendados decididos por el servidor
- `GET /challenges/highlights` devuelve los destacados (`featured_rank`, único) y los recomendados
  (el resto por orden de catálogo, sin repetir).
- Así se podrá personalizar la recomendación sin publicar otra versión de la app.
- La ruta se declara antes de `/{challenge_id}`, que si no la capturaría (hay test).

### 5. Imágenes en un bucket público de Supabase Storage
- Bucket `challenge-media` (público): son imágenes de catálogo sin datos personales y una URL
  pública se cachea; una URL firmada impediría la caché.
- La BD guarda `image_path`, con formato validado por CHECK, sin `..` ni rutas absolutas. La API
  compone `{SUPABASE_URL}/storage/v1/object/public/challenge-media/{image_path}`, así que no hay
  variable de entorno nueva.
- **Alternativa descartada: imágenes en el bundle.** Cada reto nuevo exigiría publicar otra versión
  de la app.
- Los originales y los créditos de Pexels están en `docs/brand/fotos/`.
- **Nunca** se suben a este bucket contenidos de usuarios: los vídeos irán a un bucket privado con
  URLs firmadas (Fase 4).

### 6. Compatibilidad con apps instaladas
- `discipline`, `difficulty` y `metric.kind` se publican como `string`, no como enum cerrado. El
  móvil traduce los códigos conocidos y usa una etiqueta genérica para los desconocidos
  (`Object.hasOwn`, no `in`).
- Los cambios del contrato del catálogo serán **aditivos**. Retirar o renombrar un campo exige
  versionar el endpoint.

### 7. Cambios en retos que ya están en juego (para la Fase 3)
- Cambiar `max_attempts`, la métrica o `league_eligible` de un reto con participaciones activas
  sería injusto para quien ya juega.
- **Decisión:**
  - la participación copiará sus parámetros competitivos al crearse;
  - la sincronización del catálogo se negará a cambiar campos competitivos de un reto con
    participaciones (habrá que crear un reto nuevo o archivar el anterior).
- Se implementa con las participaciones (Fase 3).

## Consecuencias
- **Positivas:**
  - el catálogo no se puede publicar incompleto ni sin seguridad;
  - el contenido está revisado en PR y desplegado de forma idempotente;
  - la paginación es estable aunque haya empates;
  - la app no necesita versión nueva para añadir retos, imágenes o cambiar la recomendación.
- **Riesgos y deuda:**
  - textos de reglas provisionales, pendientes de revisión;
  - aviso de salud legal pendiente (decisiones-pendientes #23);
  - textos solo en español: la internacionalización exigiría una tabla de traducciones;
  - sin índice para el catálogo: con decenas de filas es innecesario, se medirá si crece;
  - las imágenes no existen hasta que se suban al bucket, y entretanto el móvil muestra el fondo
    `surface`.
