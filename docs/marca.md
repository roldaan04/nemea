# NEMEA · Marca

- **Nombre:** NEMEA (escrito NEMEΛ en el wordmark: la última A es una lambda turquesa sin travesaño).
- **Origen:** Nemea, sede de los Juegos Nemeos (uno de los cuatro Juegos Panhelénicos) y escenario del primer trabajo de Heracles. A los vencedores se les coronaba con apio silvestre → isotipo "Corona".
- **Slogan:** «Hazlo. Mídelo. Supéralo.»
- **Personalidad:** 50 % competición y superación · 50 % diversión, comunidad y rivalidad sana.
- **Valores:** mérito, juego justo, progresión, accesibilidad, reconocimiento.
- **Promesa:** competir por diversión con resultados medibles, retos sociales y recompensas.

## Logos (ver `docs/referencias/logos-vista-general.png`)
- Horizontal: isotipo Corona + NEMEΛ + slogan (versión sobre oscuro, sobre blanco y sobre turquesa).
- Vertical: isotipo arriba, wordmark y slogan debajo.
- Isotipo solo; icono de app oscuro (principal) y turquesa; Λ sola para tamaños mínimos.
- Tipografía del wordmark: Sora.
- **Pack maestro:** `docs/brand/logos/` (v1.0, ver `LEEME.txt`). La app usa un subconjunto en `apps/mobile/assets/brand/`: icono iOS 1024, adaptive icon Android (foreground + monochrome, fondo `bg`), splash-icon y los SVG de isotipo, Λ y wordmark (reproducidos como componentes en `src/shared/components/logo/`).
- **Falta para fases posteriores:** icono de notificación Android (silueta blanca, Fase 7), variantes dark/tinted de icono iOS 18 (opcional), gráfico de Play Store 1024×500 (Fase 9).

## Dirección visual
Dark Sport-Tech / Deep Teal. Sistema completo en la skill `nemea-design`.

## Estado legal
La viabilidad de la marca (registros en clases 9, 41 y 42, dominios y nombres en tiendas) se estaba revisando. Hasta confirmarla, el nombre debe ser fácilmente sustituible en código (`src/shared/brand.ts` + `app.config.ts`).
