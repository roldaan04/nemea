# Componentes NEMEA · anatomía

Ubicación: `apps/mobile/src/shared/components/`. Cada componente: tipado estricto, solo tokens, `accessibilityRole`/`accessibilityLabel`, story/test de render básico.

## Button
- Props: `variant: 'primary' | 'secondary' | 'ghost'`, `size: 'md' | 'lg'`, `loading`, `disabled`, `icon?`, `fullWidth?`.
- primary: bg `primary`, texto `onPrimary` (`bodySemibold`), radio `md`, alto 52. Pressed: `primaryPressed` + escala 0.98.
- secondary: bg transparente, borde 1 `secondary`, texto `primary`.
- ghost: solo texto `primary` (enlaces tipo "Ver todos ›").
- loading: spinner del color del texto; mantiene ancho; ignora pulsaciones.

## AppIcon (ADR 0010)
- `name` semántico del registro, `variant` `functional` (trazo, por defecto) · `status` (relleno) · `reward` (duotono), `size` `sm`/`md`/`lg`/`xl`.
- `container` opcional (`primary`, `coins`, `diamonds`, `ranking`, `xp`, `success`, `warning`, `danger`, `neutral`): círculo teñido al 14 % con borde al 32 %; el icono toma el color del tinte.
- Decorativo (oculto al lector) salvo que lleve `accessibilityLabel`.

## LeagueBadge
- Pill teñida con el color del modo: `league` → trofeo relleno `ranking` + "Liga"; `free` / `soloFree` → diamante relleno `diamonds` + "Libre" / "Solo libre". `Chip` delega en él.

## RewardIcon
- `kind` `coins` · `diamond` · `xp` · `trophy` · `medal` · `crown` · `achievement`. Asset propio de `REWARD_ASSETS` si existe; si no, duotono en círculo teñido con su color.

## StatBadge
- Pill `surface` con borde: icono duotono en círculo teñido (`sm`) + cifra `bodyStrong` tabular + unidad opcional `label` `textMuted`. Se lee como una frase.

## Chip / Badge
- Pill (`radius.full`), alto `sizes.chipHeight` (28), padding horizontal `space[3]`, gap `space[1]` (rejilla de 4), bg `surface` con borde `border`.
- Variantes semánticas (`league`, `free` y `soloFree` se pintan con `LeagueBadge`):
  - `league` → icono trofeo `ranking` + "Liga" (nunca dorado: `coins` es solo monedas)
  - `free` → icono diamante `diamonds` + "Libre" (modo elegido en una participación)
  - `soloFree` → icono diamante `diamonds` + "Solo libre": reto no elegible para Liga (decisión #22)
  - `attempts` → icono repetir (trazo) + "2 intentos"
  - Las métricas económicas y competitivas llevan el icono relleno (`status`).
  - `cost` → icono moneda `coins` + "150"
  - `rewardDiamonds` → icono diamante + "50–200"
  - `percentile` → icono diamante/trofeo + "Top 1 %"
- Texto `label`, color `text`. Nunca solo color.

## TextField / Checkbox / CodeField (formularios)
- TextField: etiqueta visible siempre, alto `sizes.inputHeight`, borde `borderStrong`; error con icono + texto en `danger` (nunca solo color) y borde `danger`; contraseñas con botón «Mostrar/Ocultar contraseña».
- Checkbox: `accessibilityRole="checkbox"` con estado; caja de 24 dentro de un área táctil de 44; nunca premarcada por defecto (RGPD).
- CodeField: código de un solo uso, solo dígitos, cifras tabulares, autocompletado del sistema.

## Detalle de reto (DetailHero / ChallengeStats / InfoBlock)
- DetailHero: foto a sangre (`sizes.detailHeroHeight`) con degradado `photoScrim` y botón «Volver» redondo de 44 sobre `overlay`.
- ChallengeStats: 3 StatTile (Intentos · Monedas · Diamantes) con lectura completa («Coste: 150 monedas», «Recompensa: de 50 a 200 diamantes»).
- InfoBlock: icono `primary` + título como encabezado accesible + texto o lista de puntos `textMuted`.

## OfflineBanner
- Aviso global «Sin conexión. Revisa tu red.» con icono, rol de alerta y región en vivo; no se muestra mientras el estado de red es desconocido.

## Button destructive
- Acciones irreversibles (eliminar cuenta): sin relleno, texto `danger`, siempre tras confirmación.

## SegmentedTabs
- Fila de pills; activa: bg `primary`, texto `onPrimary`; inactiva: bg `surface`, texto `textMuted`, borde `border`.
- `accessibilityRole="tab"`, `accessibilityState={{ selected }}`.

## ChallengeCard (lista)
- Contenedor `surface`, radio `lg`, borde `border`, alto ~104.
- Izquierda: foto 96×96 recortada (radio `md` en esquina izquierda).
- Derecha: título `h3`, descripción `label` `textMuted` (2 líneas máx.), fila de chips (modo, intentos, coste).
- Chevron `textMuted` a la derecha. Toda la tarjeta pulsable.

## ChallengeHero (Inicio / Detalle)
- Foto a sangre, radio `hero` (Inicio) o 0 (Detalle), scrim degradado.
- Overline "RETO DESTACADO" (`caption`, tracking amplio, `textMuted`), título `display`, chips, botón circular `primary` con flecha.

## StatTile
- Bg `surface`, radio `lg`, borde `border`, centrado: icono duotono en círculo teñido de 36 (`iconColor`: tinte del sistema o `neutral`), cifra `h2` tabular, etiqueta `caption` `textMuted`.
- Grupo de 3 en fila con gap 8.

## BalancePill (cabecera Inicio)
- Dos `StatBadge` (moneda y diamante) con una sola lectura conjunta. Pulsable → monedero.

## ProgressRing (Ejecución)
- Anillo 200–240 px, trazo 10, pista `surface`, progreso `primary` (extremo redondeado).
- Centro: valor `counter` + "/10" `h3` `textMuted`.
- Animación del arco ≤ 220 ms por incremento.

## RankRow
- Alto 56, bg `surface`, radio `lg`. Posición (ancho fijo, tabular) · avatar 32 · nombre `bodyStrong` · puntos tabulares a la derecha.
- Usuario actual: borde 1.5 `primary` + bg `primarySoft`; se mantiene "pegado" (sticky) si queda fuera de vista.

## Podium
- Tres columnas (2.º · 1.º · 3.º), avatar 72 el 1.º y 56 los demás, anillo `primary` en el 1.º, corona `ranking` sobre los tres, insignia numérica en el avatar.
- Nombre `label`, puntos `bodyStrong` tabulares.

## LeagueSlotCard (Inicio · "Tus retos de Liga 2/3")
- Ocupado: foto + nombre + "Esta semana".
- Libre: borde discontinuo `border`, icono "+", texto "Elige tu tercer reto".

## ConfirmLeagueSheet (bottom sheet)
- Explica: consume 1 de 3 huecos semanales, irreversible al empezar el primer intento, nº de intentos, coste cubierto por bonificación semanal.
- Botones: primario "Usar como Liga", secundario "Jugar como Libre".

## ShareCard (resultado compartible)
- Formato 1080×1920 (stories) y 1080×1080. Fondo `bg` + foto con scrim, cifra protagonista `display` enorme, nombre, reto, wordmark + Λ, CTA textual «¿Te atreves a superarlo?». Generada con `react-native-view-shot`.

## EmptyState / ErrorState / Skeleton
- Empty: icono `secondary` en círculo `neutral` de 88, título `h3`, texto `textMuted`, CTA.
- Error: mensaje humano + "Reintentar".
- Skeleton: bloques `surface` con pulso suave (respeta reduceMotion).

## Celebration (logros)
- Overlay con partículas turquesa/dorado, insignia que escala 0.8 → 1, háptica `success`, botón "Compartir".
- Solo disparar desde eventos confirmados por la API (logro, récord, podio, nivel).
