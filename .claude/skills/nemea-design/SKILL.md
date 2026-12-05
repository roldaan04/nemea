---
name: nemea-design
description: Sistema visual de NEMEA (dirección Dark Sport-Tech / Deep Teal). Úsala SIEMPRE antes de crear o modificar pantallas, componentes, estilos, iconos, animaciones, imágenes o textos de interfaz de la app móvil o del admin.
---

# NEMEA · Sistema de diseño

Estética **oscura, deportiva, cinematográfica y tecnológica**. Premium sin elitismo, sin exceso "gamer". Fondos casi negros con matiz azul verdoso, tarjetas profundas, fotografía real de deporte con luz dramática y **un único acento turquesa** reconocible.

Referencias visuales (ábrelas con Read cuando diseñes una pantalla):
- `docs/referencias/moodboard-pantallas.png` — Inicio, Retos, Detalle, Ejecución, Ranking aprobados.
- `docs/referencias/logos-vista-general.png` — pack de logos NEMEA.
- `docs/brand/logos/` — pack maestro de logos (SVG/PNG, iconos de app, splash; ver `LEEME.txt`). La app solo copia el subconjunto que usa a `apps/mobile/assets/brand/`.
Las cifras e imágenes del moodboard son ilustrativas, no especificación funcional: la lógica manda (`nemea-producto`). Donde el moodboard contradiga esta skill (mayúsculas en CTA, flecha atrás en tabs, trofeo dorado), manda la skill.

Ficheros de esta skill:
- `assets/tokens.ts` → copia idéntica de `apps/mobile/src/shared/theme/tokens.ts` (un test lo verifica). Si cambias tokens, cambia ambos.
- `references/componentes.md` → anatomía de cada componente.
- `references/pantallas.md` → contenido y estados de cada pantalla.

## 1. Color

| Token | HEX | Uso |
|---|---|---|
| `bg` | `#0B1519` | Fondo de pantallas. Nunca `#000` puro. |
| `surface` | `#182628` | Cards, menús, paneles, tab bar |
| `primary` | `#26C6BD` | CTA, selección, progreso, acción. **El único acento de marca.** |
| `secondary` | `#5A8D96` | Bordes, divisores, iconos inactivos |
| `text` | `#F3FAFA` | Títulos, cifras, datos relevantes |
| `textMuted` | `#8AA3A8` | Metadatos, explicaciones |
| `onPrimary` | `#0B1519` | Texto/icono sobre turquesa |

Colores funcionales (secundarios, **nunca** compiten con el turquesa ni se usan como fondo de pantalla):
| Sistema | HEX | Significado |
|---|---|---|
| `coins` | `#F4B740` | Monedas: acceso y personalización. **Exclusivo de monedas.** |
| `diamonds` | `#4FD2F0` | Diamantes: mérito y recompensas |
| `ranking` | `#FF6E86` | Ranking, trofeos, coronas, podio y Liga (puntúa para ranking): reconocimiento |
| `xp` | `#A78BFA` | XP/niveles: progresión |

Contraste medido (WCAG):
- `text` sobre `bg` 17.5:1 · sobre `surface` 14.8:1 ✅
- `textMuted` sobre `bg` 6.9:1 · sobre `surface` 5.9:1 ✅
- `primary` sobre `bg` 8.7:1 ✅ · `onPrimary` sobre `primary` 8.7:1 ✅
- `secondary` sobre `surface` **4.2:1** ⚠️ → solo bordes, iconos o texto ≥ 18 px. Nunca texto pequeño.
- Funcionales sobre `bg`/`surface`: todos ≥ 5.7:1 ✅

**Un color, un significado:** cada color funcional representa un único sistema. El trofeo y todo lo relacionado con el ranking (chip `Liga`, podio, coronas) va siempre en `ranking`; el dorado `coins` queda reservado exclusivamente a las monedas.

Prohibido: amarillo fosforito, verde lima, neones multicolor, degradados arcoíris, ilustraciones infantiles.

## 2. Tipografía
- **Sora** (titulares, cifras grandes, wordmark) — pesos 600/700.
- **Inter** (UI, cuerpo, etiquetas) — pesos 400/500/600.
- Carga con `@expo-google-fonts/sora` y `@expo-google-fonts/inter`; no renderices hasta que estén listas (splash).
- Cifras de ranking, puntos, contadores y tiempos: `fontVariant: ['tabular-nums']` para que no "bailen".
- Escala en `tokens.ts` (`display` 40, `h1` 28, `h2` 22, `h3` 18, `body` 15, `label` 13, `caption` 11). Respeta el escalado de fuente del sistema (no bloquees `allowFontScaling`), con `maxFontSizeMultiplier` ~1.3 en chips y tab bar.
- Titulares compactos (tracking ligeramente negativo en Sora); texto corrido nunca en mayúsculas completas.

## 3. Forma, espacio y profundidad
- Espaciado en múltiplos de 4 (`space` en tokens). Margen lateral de pantalla 16–20.
- Radios: chips/pills `full`, botones 14, tarjetas 16–20, hero 24. Moderados: nada de esquinas exageradas.
- Bordes finos 1 px en `secondary` al ~35 % de opacidad (`border` en tokens).
- Sombras discretas; la profundidad viene del contraste `bg` → `surface` y de degradados oscuros sobre fotos.
- Área táctil mínima 44×44.

## 4. Componentes base (detalle en `references/componentes.md`)
- **Button** primario: fondo `primary`, texto `onPrimary` Inter 600, altura 52, ancho completo en CTA de pantalla. Secundario: fondo transparente o `surface`, borde `secondary`, texto `primary`. Estados: pressed (escala 0.98 + opacidad), disabled (opacidad 0.4), loading (spinner, mismo ancho).
- **Chip / Badge**: pill con icono + texto. Tipos: `Liga` (trofeo en `ranking`; el dorado del moodboard queda descartado: un color, un significado), `Libre` (diamante, `diamonds`), `intentos`, `coste` (moneda), `Top %`.
- **ChallengeCard**: foto a la izquierda (o hero), título Sora, descripción 2 líneas `textMuted`, fila de chips, chevron.
- **StatTile**: icono + cifra grande + etiqueta (Intentos / Monedas / Diamantes; Tiempo / Racha / Mejor racha).
- **SegmentedTabs**: pestañas pill (Todos/Liga/Libres/Mis retos; Mensual/Histórico/Amigos). Activa = fondo `primary` + texto `onPrimary`.
- **RankRow / Podium**: posición, avatar, nombre, puntos tabulares. Fila del usuario resaltada con borde `primary` + fondo `primary` al 10 %. Podio con corona (`ranking`) y anillo turquesa al 1.º.
- **BalancePill**: monedas y diamantes en cabecera de Inicio.
- **ProgressRing**: contador central de ejecución (anillo `primary`).
- **TabBar**: Inicio · Retos · Ranking · Amigos · Perfil. Icono + etiqueta siempre (no solo color).

## 5. Iconografía (ADR 0010)
- Un único set: `phosphor-react-native`, siempre a través de `AppIcon` y del registro semántico
  `src/shared/icons/registry.ts` (`name="coins"`, nunca el nombre de la librería ni un import
  desde la raíz del paquete).
- Tres categorías, con su peso en los tokens (`iconWeight`):
  - **funcional** (navegación y acciones) → `regular`, en trazo y color de texto;
  - **estado** (validado, error, sin conexión, Liga/Libre, pestaña activa) → `fill`;
  - **recompensa** (monedas, diamantes, XP, trofeos, logros) → `duotone` dentro de un contenedor
    teñido.
- Contenedores: círculo o cuadrado redondeado con el color del sistema al 14 % y borde de 1 px al
  32 % (`iconTints`, `iconContainer`). Úsalos en métricas, recompensas y estados vacíos; los
  iconos funcionales van sueltos.
- Componentes: `AppIcon`, `StatBadge`, `StatTile`, `LeagueBadge`, `RewardIcon`.
- Recompensas especiales con dibujo propio: PNG transparente en `assets/rewards/`, registrado en
  `REWARD_ASSETS`. `RewardIcon` lo usa si existe.
- Nada de emojis Unicode en la UI.

## 6. Fotografía
- Personas reales haciendo deporte, luz dramática natural, composición dinámica, fondos oscuros.
- Sobre fotos: degradado `bg` de 0 → 85 % hacia la zona de texto para garantizar legibilidad.
- `expo-image` con placeholder `surface` y transición corta. Nunca fotos de stock "sonrientes de gimnasio".

## 7. Movimiento
- Por defecto: transiciones sobrias 150–250 ms, easing estándar (`react-native-reanimated`).
- **Brillos, partículas, confeti y háptica fuerte SOLO** para: logro desbloqueado, récord personal, podio/victoria, subida de nivel, fin de temporada.
- Respeta `reduceMotion` del sistema: sustituye animaciones por fundidos.
- Háptica (`expo-haptics`): ligera en selección; `success` en récord/logro.

## 8. Marca dentro de la app
- **Wordmark**: "NEME" en `text` + "Λ" (lambda, sin travesaño) en `primary`, trazado en Sora 700. En la app se usa el componente `Wordmark` (`src/shared/components/logo/`), que reproduce el SVG definitivo con colores de tokens; no lo compongas como texto.
- **Isotipo "Corona"**: Λ turquesa redondeada entre dos ramas de laurel blancas (sobre oscuro) u oscuras (sobre turquesa/blanco). Solo para splash, icono de app, login y piezas compartibles; **no** en cada pantalla.
- **Λ sola** (`assets/lambda.svg`, SVG definitivo del isotipo simple; componente `Lambda`): favicon, tamaños < 32 px, marca de agua discreta en tarjetas compartibles.
- Slogan: **«Hazlo. Mídelo. Supéralo.»** — "Supéralo." en `primary`.
- Icono de app: variante oscura (`bg` + corona blanca + Λ turquesa) como principal; variante turquesa para promos.

## 9. Voz y textos (UI copy)
- Directa, retadora y amistosa. Tuteo. Frases cortas. Español de España.
- Ejemplos: «Te han superado. ¿Recuperas tu puesto?» · «Te faltan 12 puntos para el top 3 de tu grupo.» · «Nuevo récord. Ahora a por el siguiente.» · CTA: «Comenzar reto», «Retar a un amigo», «Ver ranking».
- Nunca culpabilizar ni presionar con dinero ("¡Compra ya!"). La compra se ofrece, no se empuja.
- Explica las reglas competitivas en claro antes de acciones irreversibles (p. ej. "Usar como reto de Liga consume 1 de tus 3 huecos semanales y no se puede deshacer").

## 10. Accesibilidad (obligatorio)
- No depender solo del color: Liga/Libre, estados y posiciones llevan icono + texto.
- `accessibilityLabel` en todo lo pulsable que no tenga texto; anuncia cifras completas ("Posición 12, 1.240 puntos").
- Estados claros en cada pantalla: carga (skeletons `surface`), vacío (mensaje + CTA), error (mensaje + reintentar), offline.
- Tema único oscuro en v1 (no hay modo claro); fija `userInterfaceStyle: "dark"` y `StatusBar` clara.

## Checklist antes de dar una pantalla por buena
- [ ] Solo tokens; cero hex o tamaños sueltos.
- [ ] Un solo CTA primario turquesa visible por pantalla.
- [ ] Cifras clave grandes, Sora, tabulares.
- [ ] Contrastes según tabla (nada de texto pequeño en `secondary`).
- [ ] Estados carga / vacío / error / offline.
- [ ] Labels accesibles y área táctil ≥ 44.
- [ ] Animaciones especiales solo en momentos de logro, con `reduceMotion`.
- [ ] Textos en español, tono NEMEA.
- [ ] Se ve bien en pantalla pequeña (iPhone SE / Android 360 dp) y grande.
