# Propuesta de catálogo v2 (borrador para aprobar)

- **Estado:** propuesta, pendiente de tu aprobación (decisiones-pendientes #24 y #25).
- **Fecha:** 2026-12-05
- **Fuente actual:** `apps/api/app/modules/challenges/seed_data.py` (catálogo provisional del 2026-11-06).

Cuando lo apruebes (entero o con cambios), paso lo aprobado al seed, lo sincronizo con
`seed_challenges` y cierro #24 y #25. Cada punto lleva un número para que puedas responder
«sí a todo salvo T2 y P3», por ejemplo.

## Resumen

| Reto | Modo | Cambio propuesto |
|---|---|---|
| Triples seguidos | Liga | Distancia mínima fija y pocas aclaraciones de reglas. |
| Dominio de balón | Liga | Aclarar la superficie y el corte a los 10 minutos. |
| 100 metros | **Solo libre** (ya lo es) | El revisor mide el tiempo con el vídeo; la idea GPS/Strava queda para más adelante (#11). |
| Dominadas | Liga | Aclarar «barbilla por encima» y prohibir lastre y ayudas. |
| Flexiones 1 minuto | Liga | Cuándo empieza el minuto y qué pasa si el pecho toca el suelo. |
| Precisión | Borrador → **Liga** | Se convierte en **«Tiros libres seguidos»**. |

Quedarían 5 retos de Liga para 3 huecos por semana y 1 Libre. No cambia ninguna cifra (intentos,
coste ni diamantes): se ajustarán con datos reales.

---

## Triples seguidos

- **T1 · Distancia fija.** Las pistas tienen líneas de 3 distintas (FIBA 6,75 m, NBA 7,24 m,
  colegios a veces menos), así que hoy no todos tiran desde la misma distancia. Propuesta: «Línea
  FIBA (6,75 m) o más lejos. Si tu pista no la tiene, o está más cerca, marca 6,75 m desde el centro
  del aro proyectado en el suelo.»
- **T2 · Balón.** Hoy no se dice. Propuesta: «Balón de talla 7 o 6.» No se puede comprobar bien
  en vídeo, así que es una norma de juego limpio, no de validación. Alternativa: talla libre.
- **T3 · Lanzamientos en suspensión.** Propuesta: aclarar que al aterrizar puedes pisar la línea o
  la zona; lo que cuenta es dónde están los pies **al despegar**. Así se evita rechazar triples
  buenos.
- Sin cambios: el intento termina con el primer fallo o tras 15 s entre tiros, y el plano debe
  mostrar canasta, línea y pies.

## Dominio de balón

- **D1 · Superficie.** Propuesta: «Cualquier superficie. Si el balón bota en el suelo, el intento
  termina, aunque sea en césped.»
- **D2 · Corte a los 10 minutos.** Ya existe. Propuesta: añadir a la técnica «Si llegas a los 10
  minutos, enhorabuena: es la marca máxima del reto», y avisar en la grabación (la app ya corta por
  duración). Así nadie se sorprende si se le corta el vídeo.
- Sin cambios: balón talla 5, el primer toque cuenta como 1, y brazos y manos no valen.

## 100 metros (Solo libre)

- **C1 · Cómo se valida el tiempo.** Hoy el tiempo lo declara el jugador. Propuesta para la
  sección de validación: «El revisor mide el tiempo con el vídeo, desde tu primer movimiento hasta
  que el torso cruza la meta, y lo redondea a la décima. Si no se ven claras la salida y la
  llegada, el intento se rechaza.» Se redondea a la décima porque, a 30 fotogramas por segundo,
  el vídeo no da centésimas fiables. El panel ya permite corregir el valor.
- **C2 · Se queda en Solo libre** (decisión del 2026-12-05). Idea futura (#11): aceptar el vídeo
  junto con una captura de una app GPS tipo Strava. Está anotada en decisiones-pendientes.
- **C3 · Distancia.** Propuesta: «Pista de atletismo (100 m marcados) o recorrido llano medido con
  cinta métrica o rueda de medir. Una medida con el GPS del móvil no vale.»

## Dominadas

- **M1 · Barbilla por encima.** Propuesta: «La barbilla supera la barra con la cabeza en posición
  natural; estirar el cuello hacia arriba no vale.»
- **M2 · Sin ayudas.** Propuesta: «Sin lastre, bandas elásticas ni ganchos o correas de agarre.
  Puedes usar magnesio y guantes normales.»
- Sin cambios: se empieza con los brazos totalmente estirados, sin kipping, y el intento termina
  tras 5 s sin repetición o al soltar la barra.

## Flexiones 1 minuto

- **F1 · Inicio del minuto.** Ya dice que empieza con la primera flexión. Propuesta: añadir «Si
  puedes, ten un cronómetro visible en el vídeo; si no, el revisor cuenta los 60 s desde la
  primera bajada.»
- **F2 · Pecho.** Hoy, si el pecho toca el suelo, el intento termina. Es duro para rozar el suelo
  sin querer. Propuesta: «Rozar el suelo con el pecho no termina el intento; apoyarse o descansar
  abajo, sí.»
- Sin cambios: codos a 90° como mínimo, cuerpo recto y descanso solo arriba.

## Precisión → «Tiros libres seguidos» (Liga)

Hoy es un borrador sin definir (#24). El requisito era evitar techos bajos (tipo «aciertos de 10»),
que generan muchos empates.

**P1 · Propuesta: «Tiros libres seguidos»**
- **Descripción:** «¿Cuántos tiros libres encadenas sin fallar?»
- **Ficha:** baloncesto, dificultad media, Liga, 2 intentos. Coste de 100 monedas y 30–120
  diamantes, como Dominadas.
- **Formato:** lanza tiros libres uno tras otro desde la línea de tiro libre (4,60 m desde el
  tablero, 5,80 m desde la línea de fondo). Cuenta cuántos encestas seguidos.
- **Qué cuenta:** canasta con los pies detrás de la línea, sin pisarla hasta que el balón toque el
  aro o entre.
- **Fin del intento:** el primer fallo, pisar la línea o más de 15 s entre tiros.
- **Validación:** un plano sin cortes en el que se vean la canasta, la línea y los pies.
- **Por qué este:** tiene techo alto (un buen tirador encadena decenas, un profesional cientos),
  se monta en cualquier pista con aro, se valida con un vídeo como el de Triples y premia la
  precisión pura, no la fuerza.

**P2 · Alternativa con balón de fútbol: «Pases a la pared en 30 s».** Pases con el pie contra una
pared desde 2 m, controlando la vuelta; cuentan los pases en 30 segundos. Techo alto y sin
material, pero mide más rapidez que precisión, y la distancia de 2 m es difícil de comprobar en
vídeo.

**P3 · Slug.** Como «Precisión» nunca se publicó, se renombra a `tiros-libres-seguidos`. La fila
borrador que hay en la BD se puede borrar o dejar oculta.

## Añadidos opcionales (no imprescindibles para lanzar)

- **O1 · «Plancha máxima»** (fuerza, tiempo, mejor el mayor). Sin material y para cualquier nivel.
  Necesita que la API acepte `time` con `better = higher`; lo comprobaría antes.
- **O2 · «Comba 1 minuto»** (saltos a la comba en 60 s). Fácil de validar y de montar.

Mi recomendación: aprobar T1–T3, D1–D2, C1–C3, M1–M2, F1–F2, P1 y P3 ahora. Dejar O1 y O2 para
cuando haya datos de uso.
