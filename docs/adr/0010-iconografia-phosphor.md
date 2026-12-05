# ADR 0010 · Iconografía con Phosphor: registro semántico y tres categorías

- **Estado:** aceptado
- **Fecha:** 2026-12-05
- **Fase:** transversal (diseño)

## Contexto

La interfaz se veía plana, y algunos símbolos parecían emojis del sistema en lugar de iconos de
producto. No había emojis Unicode en la UI. El efecto venía de los iconos de lucide rellenos con
un color plano (moneda, diamante, trofeo, estrella), puestos sueltos junto al texto.

Además, lucide se importaba desde la raíz del paquete. Metro no descarta código no usado, así que
el bundle llevaba el catálogo entero de lucide.

## Decisión

1. **Un solo set: `phosphor-react-native`.** Se retira `lucide-react-native`. Phosphor tiene seis
   pesos por icono (incluidos `fill` y `duotone`), y eso permite separar las categorías sin
   mezclar sets.
2. **Registro semántico** (`src/shared/icons/registry.ts`). Las pantallas piden iconos por su
   significado (`'coins'`, `'back'`, `'ranking'`) y nunca importan la librería. Cambiar un dibujo
   o la librería cuesta un cambio en un solo archivo. El tipo `IconName` se deriva del registro.
3. **Imports por ruta.** Cada icono se importa desde `phosphor-react-native/src/icons/X`, que el
   paquete publica en su campo `exports`. Importar desde la raíz metería en el bundle los 1.512
   iconos con todos sus pesos.
4. **Tres categorías, con su peso en los tokens** (`iconWeight`):
   | Categoría    | Peso                                      | Uso                                                                                        |
   | ------------ | ----------------------------------------- | ------------------------------------------------------------------------------------------ |
   | `functional` | `regular` (trazo)                         | Navegación y acciones: atrás, cerrar, compartir, chevron…                                  |
   | `status`     | `fill`                                    | Estados y etiquetas importantes: validado, error, sin conexión, Liga/Libre, pestaña activa |
   | `reward`     | `duotone`, dentro de un contenedor teñido | Monedas, diamantes, XP, trofeos, logros, celebraciones                                     |
5. **Contenedores.** Los iconos de métrica y recompensa van dentro de un círculo (o cuadrado
   redondeado):
   - fondo: el color del sistema al 14 %;
   - borde de 1 px al 32 %.

   Valores en los tokens `iconTints` (por sistema, más `neutral`) e `iconContainer` (lado por
   tamaño).

6. **Componentes reutilizables** en `src/shared/components`:
   - `AppIcon`: icono base. Decorativo, y por tanto oculto al lector de pantalla, salvo que lleve
     etiqueta.
   - `StatBadge`: métrica en pill, para saldos.
   - `StatTile`: icono teñido, cifra y etiqueta.
   - `LeagueBadge`: Liga, Libre o Solo libre; `Chip` delega en él.
   - `RewardIcon`: recompensa con un asset propio o, si no lo hay, con duotono.
7. **Assets de recompensa.**
   - `REWARD_ASSETS` (`src/shared/icons/rewardAssets.ts`) y `assets/rewards/` quedan preparados
     para PNG con fondo transparente (@1x/@2x/@3x). Hoy están vacíos.
   - Cuando diseño entregue un trofeo o una medalla propios, se registran ahí y ninguna pantalla
     cambia.
   - Se elige PNG, y no SVG importado como componente, para no añadir
     `react-native-svg-transformer`.

## Alternativas descartadas

- **Mantener lucide y quitar solo el relleno.** Lucide solo tiene trazo: el duotono y los estados
  rellenos no serían posibles sin otro set.
- **Mezclar sets** (lucide para acciones y otro para recompensas). Rompe la coherencia del trazo y
  duplica dependencias.
- **Importar Phosphor desde la raíz.** Es más cómodo, pero mete todo el catálogo en el bundle.
- **SVG propios para todo.** Costoso de mantener. Se reserva para las recompensas especiales
  (punto 7).

## Consecuencias

- **Bundle Android** (JS, `expo export --no-bytecode`): de 4.972 KB a 3.238 KB (−35 %). Ahora
  solo entran los iconos registrados.
- **Jest** no transforma el TSX de `node_modules`. `jest.config.js` mapea
  `phosphor-react-native/src/icons/*` al build CommonJS equivalente del propio paquete.
- **Sin cambios de lógica ni de contratos de API.** Solo cambia la presentación.
- **Añadir un icono** es una línea de import y una entrada en `ICONS`, con un nombre semántico.
  Antes de añadir uno, comprueba que no exista ya un nombre equivalente.
- **Verificación visual.** Se revisa en el dispositivo (Expo Go). Los tests cubren estructura y
  accesibilidad, no el aspecto.
