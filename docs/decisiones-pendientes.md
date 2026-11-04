# NEMEA · Decisiones pendientes

Claude Code: si una tarea depende de algo de esta lista, **pregunta** antes de asumir. Cuando se decida, muévelo a "Decidido" con fecha.

## Producto y reglas
1. Zona horaria de negocio y corte semanal (propuesta: `Europe/Madrid`, lunes 00:00) y de temporada (mes natural).
2. ¿Se puede liberar un hueco de Liga si el usuario lo marca pero no inicia el primer intento? ¿Caduca a fin de semana?
3. Resultado de la participación: ¿mejor intento validado o último intento?
4. Ventana de comparación para puntuar un reto de Liga: ¿participantes de la misma semana, de la temporada, o histórico del reto? ¿Se recalculan los puntos cuando entran más participantes?
5. Desempates (mismo resultado): ¿mismos puntos? ¿gana quien lo hizo antes?
6. Puntuación con pocos participantes (n < 20): cómo aplicar percentiles.
7. Coste de las participaciones de Liga: si la bonificación semanal siempre lo cubre, ¿tiene sentido cobrar? ¿La bonificación caduca o se acumula? (El PDF dice que las monedas se usan para "retos cosméticos"; aclarar si se refiere a cosméticos y a Retos Libres.)
8. Parámetros del tope de diamantes en Libres (por reto, por día, decreciente).
9. Tablas de XP por nivel y recompensas de nivel.
10. ¿Los Retos Libres pueden repetirse indefinidamente? ¿Cuentan para récord personal todas las veces?
22. Chip «Liga»/«Libre» en listados de retos (moodboard): ¿indica que el reto es **elegible** para Liga (no todos lo serían), o es solo una sugerencia? Según R1 el usuario elige Liga o Libre antes del primer intento. Propuesta: campo `league_eligible` en `challenges`; el chip muestra «Liga» si es elegible y el usuario decide al empezar. Afecta a Fase 2 (modelo y catálogo).

## Validación
11. Fase 1: validación manual por admin (según arquitectura). El moodboard menciona "detección automática": ¿objetivo futuro? ¿Qué retos son validables solo con vídeo?
12. Plazo máximo de validación y qué ve el usuario mientras tanto.
13. Retención de vídeos, quién los ve (¿solo admin?, ¿amigos?), y borrado.

## Legal y tiendas
14. Viabilidad de la marca NEMEA (clases 9/41/42) y dominio definitivo antes de assets públicos.
    - **Provisional (2026-11-04):** bundle id iOS y package Android `com.tuadministrativo.nemea`, scheme `nemea`, centralizados en `apps/mobile/src/shared/brand.ts`. Cerrar antes de la primera subida a tiendas (Fase 9): cambiarlos después crea una app nueva.
15. Edad mínima y tratamiento de menores (vídeos de personas, ranking público, chat de grupo).
16. RGPD: base legal para vídeos, consentimiento de anuncios (UMP en UE, ATT en iOS), política de privacidad.
17. Compras: monedas y Premium deben ir por IAP de Apple/Google; ¿RevenueCat o integración directa?
18. Premios reales con diamantes (fase futura): revisar normativa de sorteos/juego para evitar que se considere apuesta.

## Diseño
20. Colores de estado (success/warning/danger) propuestos en `tokens.ts`: validar en pantallas reales.

## Decidido
- **#19 · Tipografías y logos (2026-11-04):** Sora (titulares, cifras, wordmark) + Inter (UI). SVG definitivos del pack v1.0 en `docs/brand/logos/`.
- **#21 · Modo de color (2026-11-04):** v1 solo modo oscuro (`userInterfaceStyle: 'dark'`). Un modo claro futuro requeriría revisar tokens y contrastes.
- **Color del ranking (2026-11-04):** trofeo, coronas, podio y chip de Liga en `ranking`; `coins` exclusivo de monedas (un color, un significado).
