# NEMEA · Especificación de producto (v1)

## 1. Resumen
Aplicación de competición física y habilidad: los usuarios participan en retos medibles, compiten en rankings, progresan por niveles y logros, obtienen diamantes por rendimiento y usan monedas para acceder a más contenido y personalizar su experiencia.

Objetivos: competición justa · recurrencia · viralidad social · monetización sin pay-to-win.

**Principio central:** el dinero puede dar más contenido, comodidad y personalización; nunca más capacidad de puntuar en el ranking global que otro usuario.

| Sistema | Función | ¿Comprable? |
|---|---|---|
| 🪙 Monedas | Acceso a retos no clasificatorios y cosméticos | Sí |
| 💎 Diamantes | Recompensa por rendimiento; futura tienda de premios | No |
| 🏆 Puntos de ranking | Determinan la clasificación competitiva | No |
| ⭐ XP | Progresión y nivel de cuenta | No directamente |

## 2. Bucle principal
1. El usuario descubre los retos disponibles.
2. Antes de empezar decide si el reto será de **Liga** o **Libre**.
3. Si es Liga, consume 1 de sus **3 huecos semanales**.
4. Realiza los intentos definidos por el reto (no se compran intentos).
5. Se valida el resultado y se compara con los demás.
6. Obtiene puntos de ranking (si Liga), XP y diamantes según rendimiento.
7. Consulta su posición mensual, histórica y frente a amigos.
8. Comparte el resultado o reta a otra persona.
9. Vuelve para mantener racha, mejorar récords y completar retos.

## 3. Tipos de reto
### Liga
- Máx. 3 participaciones clasificatorias por semana; el usuario elige cuáles antes de empezar.
- Puntúan para el ranking global y de temporada. Dan puntos, XP y diamantes.
- No se compran huecos adicionales. Irreversible desde el primer intento.
- Bonificación semanal de monedas reservada para cubrir las 3 participaciones.

### Libres
- Ilimitados según catálogo. No dan puntos de ranking.
- Sí dan XP, diamantes, récords y logros. Coste y recompensa variables según dificultad.
- Principal vía de uso adicional, diversión, progresión y monetización.

## 4. Intentos y publicidad
- Cada reto define sus intentos (1, 2, 3…), idénticos para todos. No se compran.
- Free: anuncio corto antes de desbloquear el siguiente intento. Premium: mismos intentos, sin anuncios.

## 5. Economía de monedas
- Monedas semanales (450) en el saldo normal, suficientes para las 3 participaciones de Liga; más 500 de bienvenida y 50 por semana con actividad validada. Nada más gratis (ADR 0009).
- Se compran con dinero real (Fase 8) o se ganan como arriba.
- Uso: entradas de Liga y Libres, y cosméticos (skins, etc.).
- No compran diamantes, puntos de ranking ni intentos.

## 6. Diamantes
- No se compran. Se obtienen por rendimiento en retos validados.
- Mínimo para todo el que completa; bastante más para los mejores. En Libres varían según dificultad/coste.
- Fase 1 sin premios reales: tienda "Próximamente".
- Se reparten al cerrar la semana, con la clasificación final, nunca al validar (ADR 0009).
- Protección: tope semanal en Libres (provisional) para evitar farmeo con monedas compradas cuando haya premios reales.

## 7. Ranking
- Basado exclusivamente en puntos de Retos de Liga.
- Mensual/temporada · Histórico · Amigos o grupo privado.
- Temporada = 1 mes: cierre, reparto de XP, nueva temporada; historial visible.
- Puntuación provisional: 1.º 120 · 2.º 110 · 3.º 105 · Top 5 % ≈95 · Top 10 % ≈90 · Top 20 % ≈80 · Top 50 % ≈50 · Top 70 % ≈30 · Resto bajo > 0. Todos los validados puntúan; suavizar saltos entre percentiles.

## 8. XP, niveles y progresión
- XP base por completar + bonus por posición + bonus de fin de temporada.
- Niveles acumulativos (no se reinician) que desbloquean recompensas, cosméticos, títulos y elementos visuales.
- Récord personal por reto; mejorarlo da feedback visible y compartible.
- Logros iniciales: 🏅 Primer reto · 🔥 4 semanas consecutivas · 🏆 Primer podio · ⚽ 500 toques · 🏀 10 triples · 💎 Primeros 100 diamantes · 👑 Ganador de temporada.

## 9. Social
- Grupos privados con ranking interno (mismos puntos de Liga), chat, comparación directa, avisos de cambio de posición.
- Notificaciones: «Jorge te acaba de superar por 8 puntos.» · «Te faltan 12 puntos para entrar en el top 3 de tu grupo.» · «Carlos acaba de superar tu récord en el reto de toques.»
- Cada resultado → pieza compartible con deep link: «Jorge ha conseguido 217 toques. ¿Quieres superarle?» → botón al reto.

## 10. Free y Premium
| Free | Premium |
|---|---|
| Cuenta completa y acceso competitivo | Misma capacidad competitiva |
| Publicidad ligera | Sin anuncios |
| Monedas generales limitadas | Monedas extra semanales para Libres |
| Cosméticos estándar | Cosméticos exclusivos |
| Social básico | Ligas privadas premium y social ampliado |
| Retos estándar | Retos Libres exclusivos |

Premium nunca da más retos clasificatorios, puntos, intentos de Liga ni multiplicadores. Las ligas privadas Premium pueden dar recompensas internas pero no alteran el ranking global.

## 11. Cosméticos
Marcos de avatar, avatares, fondos de perfil, insignias, títulos, celebraciones/animaciones, exclusivos de temporada o Premium. Vía de gasto recurrente sin alterar la competición.

## 12. Anti-pay-to-win
| Permitido | No permitido |
|---|---|
| Comprar monedas para Retos Libres | Comprar más huecos de Liga |
| Comprar cosméticos | Comprar puntos de ranking |
| Premium sin anuncios | Más intentos clasificatorios por pagar |
| Premium con monedas extra para Libres | Multiplicadores de puntos |
| Retos Libres exclusivos | Comprar diamantes |
| Jugar más por diversión/recompensas | Convertir dinero en posición global |
