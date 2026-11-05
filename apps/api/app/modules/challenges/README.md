# Módulo `challenges` · Catálogo de retos

**Responsabilidad:** catálogo de retos (solo lectura para los usuarios): listado paginado con
filtro Liga / «Solo libre», destacados y recomendados de Inicio, y ficha completa de cada reto.

| Archivo | Papel |
|---|---|
| `router.py` | `GET /challenges`, `GET /challenges/highlights`, `GET /challenges/{challenge_id}`. **`/highlights` va antes de `/{challenge_id}`** (si no, se leería como UUID → 422; hay test). |
| `service.py` | Consultas del catálogo publicado y mapeo al contrato. Compone `image_url`. |
| `pagination.py` | Cursor opaco keyset `(sort_order, id)`, versionado y **ligado al filtro** `league_eligible` con el que se creó. |
| `models.py` | `Challenge` y sus CHECK (incluido `published_complete`). |
| `schemas.py` | Contratos de salida. Valores que pueden crecer (`discipline`, `difficulty`, `metric.kind`) van como `string`. |
| `errors.py` | `challenge_not_found` (404), `invalid_cursor` (422). |
| `seed_data.py` | Catálogo inicial versionado en git: fuente de verdad del contenido. |
| `catalog_sync.py` | Upsert idempotente del seed por `slug`. |

## Entidad `challenges`
- `slug` estable (enlaces profundos), `status` `draft | published | archived`.
- Solo `published` se expone. Un borrador puede tener solo slug y título; el CHECK
  `published_complete` exige que todo reto publicado o archivado tenga todos sus campos, con
  calentamiento y seguridad no vacíos.
- Cifras de negocio por reto en la BD: `max_attempts`, `entry_cost_coins`, `diamonds_min/max`.
- `featured_rank` (único, solo en publicados) ordena los destacados de Inicio.
- `image_path`: ruta dentro del bucket **público** `challenge-media` de Supabase Storage. La URL
  es `{SUPABASE_URL}/storage/v1/object/public/challenge-media/{image_path}`. Nunca se suben ahí
  contenidos de usuarios (los vídeos irán a un bucket privado, Fase 4).

## Reglas que aplica
- **R6:** `max_attempts` lo define el reto y es igual para todos
  (`tests/rules/test_r6_attempts_defined_by_challenge.py`).
- **R1b / decisión #22:** `league_eligible` se expone y filtra (`true` = pestaña Liga, `false` =
  «Solo libre»). Rechazar jugar en Liga un reto no elegible llega con las participaciones (Fase 3).
- **R15:** rango de diamantes `0 ≤ min ≤ max` (CHECK).

## Seed del catálogo
```bash
uv run alembic upgrade head
uv run python -m app.scripts.seed_challenges
```
- **Escribe en la base de datos de la API** (`DATABASE_URL`): en desarrollo, el PostgreSQL de
  Docker (`localhost:5433`). **No escribe en Supabase** ni sube imágenes.
- Idempotente: solo inserta lo nuevo y actualiza lo que cambió; repetirlo no escribe nada.
- No borra retos que falten en el seed: para retirar uno, márcalo `archived`.
- El seed manda: no edites el catálogo a mano en la BD, porque la siguiente sincronización lo
  sobrescribe.
- **Antes de la Fase 3:** cuando existan participaciones, cambiar campos competitivos
  (`max_attempts`, métrica, `league_eligible`) de un reto en juego será injusto. La participación
  copiará sus parámetros al crearse y la sincronización deberá negarse a cambiarlos (ADR 0003).

## Dependencias
`app.core.auth` (todas las rutas requieren sesión), `app.core.config`
(`supabase_storage_public_url`).
