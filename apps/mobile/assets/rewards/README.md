# Assets de recompensa

Dibujos propios para recompensas especiales (trofeos, monedas, medallas, insignias). Hoy no hay
ninguno: `RewardIcon` usa el icono duotono de Phosphor dentro de un círculo teñido (ADR 0010).

## Cómo añadir uno

1. Formato: PNG con **fondo transparente** a `@1x`, `@2x` y `@3x` (`trophy.png`, `trophy@2x.png`,
   `trophy@3x.png`), lienzo cuadrado y el motivo centrado con ~8 % de margen. Si el original es SVG,
   expórtalo a PNG: así no hace falta `react-native-svg-transformer`.
2. Nombre en kebab-case con la clave de la recompensa: `coins`, `diamond`, `xp`, `trophy`, `medal`,
   `crown`, `achievement`.
3. Regístralo en `src/shared/icons/rewardAssets.ts` (`REWARD_ASSETS`).
4. Colores: respeta la paleta (un color, un significado: dorado solo para monedas, rosa `ranking`
   para trofeos y coronas, cian para diamantes, violeta para XP).
