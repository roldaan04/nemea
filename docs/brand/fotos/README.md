# Fotos del catálogo de retos

Originales (ya recortados) de las imágenes que sirve el bucket **público** `challenge-media` de
Supabase Storage. La app no las incluye en el bundle: la API devuelve su URL
(`{SUPABASE_URL}/storage/v1/object/public/challenge-media/{image_path}`).

## Subida al bucket

Bucket `challenge-media` (público). Cada archivo va en la carpeta `challenges/` del bucket, con el
nombre exacto de `image_path` en `apps/api/app/modules/challenges/seed_data.py` (un test lo
comprueba: `challenges/{slug}.jpg`).

| Archivo de esta carpeta | Ruta en el bucket (`image_path`) |
| --- | --- |
| `challenges/triples-seguidos.jpg` | `challenges/triples-seguidos.jpg` |
| `challenges/dominio-de-balon.jpg` | `challenges/dominio-de-balon.jpg` |
| `challenges/100-metros.jpg` | `challenges/100-metros.jpg` |
| `challenges/dominadas.jpg` | `challenges/dominadas.jpg` |
| `challenges/flexiones-1-minuto.jpg` | `challenges/flexiones-1-minuto.jpg` |
| `challenges/tiros-libres-seguidos.jpg` | `challenges/tiros-libres-seguidos.jpg` |

«Precisión» es un borrador sin imagen. Un test comprueba que cada reto publicado tiene aquí su foto. Nunca subas a este bucket contenido de usuarios: los vídeos
irán a un bucket privado (Fase 4).

## Formato

Recorte central 4:3, 960 × 720 px, JPEG calidad 74 progresivo, sin metadatos EXIF.

## Licencia y créditos

[Licencia de Pexels](https://www.pexels.com/license/), comprobada el 2026-11-06:

- Uso gratuito, también comercial.
- Atribución no obligatoria (la dejamos igualmente).
- Se permite modificar las fotos.
- Prohibido:
  - vender copias sin modificar;
  - sugerir que las personas o marcas que aparecen respaldan el producto;
  - redistribuirlas en otras plataformas de stock;
  - usarlas como parte de una marca.

Se han elegido tomas sin caras reconocibles.

| Archivo | Foto original | Autor (Pexels) | Descarga |
| --- | --- | --- | --- |
| `triples-seguidos.jpg` | https://www.pexels.com/photo/basketball-swishing-through-hoop-in-indoor-stadium-31040982/ | Samet Burak Dağlıoğlu | 2026-11-04 |
| `dominio-de-balon.jpg` | https://www.pexels.com/photo/man-doing-keepie-uppies-16543176/ | Usuario de Pexels 535150482 | 2026-11-04 |
| `100-metros.jpg` | https://www.pexels.com/photo/a-close-up-shot-of-an-athlete-on-a-race-track-13159243/ | Thomas Ronveaux | 2026-11-04 |
| `dominadas.jpg` | https://www.pexels.com/photo/man-in-gray-tank-top-doing-pull-ups-on-black-pull-up-bar-5837209/ | RDNE Stock project | 2026-11-06 |
| `flexiones-1-minuto.jpg` | https://www.pexels.com/photo/a-shirtless-tattooed-man-doing-push-ups-on-the-concrete-floor-5320032/ | cottonbro studio | 2026-11-06 (recortada de nuevo a 4:3) |
| `tiros-libres-seguidos.jpg` | https://www.pexels.com/photo/basketball-hoop-and-ball-at-night-in-dubai-41089196/ | Rizwan Khan | 2026-12-06 (recorte 4:3 centrado en el aro; sin personas) |
