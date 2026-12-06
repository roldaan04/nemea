"""Catálogo inicial de retos, versionado en git (fuente de verdad del contenido).

`app.scripts.seed_challenges` lo sincroniza con la BD de la API por `slug`.

ESTADO DEL CONTENIDO: catálogo v2, aprobado el 2026-12-06 (`docs/catalogo-propuesta.md`,
decisiones-pendientes #24 y #25).
- Cifras (intentos, coste y diamantes): provisionales; se ajustarán con datos reales.
- Textos de reglas, técnica, validación, calentamiento y seguridad: aprobados. No son texto legal:
  el aviso de salud de los Términos lo redactará un profesional (#23).
- «Precisión» nunca se publicó: queda como borrador oculto y la sustituye «Tiros libres seguidos»
  (P1, P3).
"""

from dataclasses import dataclass
from typing import Final, Literal

KNOWN_DISCIPLINES: Final = ("basketball", "football", "athletics", "strength")

# Recomendaciones comunes a todos los retos físicos (se añaden a las específicas de cada uno).
_COMMON_SAFETY: Final = (
    "Para si notas dolor, mareo o falta de aire anormal. Ningún resultado vale una lesión.",
    "No lo hagas si estás lesionado o convaleciente.",
)


@dataclass(frozen=True, slots=True, kw_only=True)
class ChallengeSeed:
    """Un reto del catálogo. En borradores solo son obligatorios slug, título y orden."""

    slug: str
    title: str
    status: Literal["draft", "published"]
    sort_order: int
    featured_rank: int | None = None
    short_description: str | None = None
    discipline: str | None = None
    difficulty: Literal["easy", "medium", "hard"] | None = None
    league_eligible: bool = False
    max_attempts: int | None = None
    entry_cost_coins: int | None = None
    diamonds_min: int | None = None
    diamonds_max: int | None = None
    metric_kind: Literal["count", "time"] | None = None
    better: Literal["higher", "lower"] | None = None
    unit_label: str | None = None
    time_limit_seconds: int | None = None
    format: str | None = None
    scoring: str | None = None
    attempt_end: str | None = None
    rules: tuple[str, ...] | None = None
    validation: str | None = None
    technique: str | None = None
    warm_up: tuple[str, ...] | None = None
    safety: tuple[str, ...] | None = None
    image_path: str | None = None


CHALLENGES: Final[tuple[ChallengeSeed, ...]] = (
    ChallengeSeed(
        slug="triples-seguidos",
        title="Triples seguidos",
        status="published",
        sort_order=10,
        featured_rank=1,
        short_description="¿Cuántos triples encadenas sin fallar?",
        discipline="basketball",
        difficulty="hard",
        league_eligible=True,
        max_attempts=2,
        entry_cost_coins=150,
        diamonds_min=50,
        diamonds_max=200,
        metric_kind="count",
        better="higher",
        unit_label="triples",
        format=(
            "Lanza triples uno tras otro desde detrás de la línea de 3 puntos. Cuenta cuántos "
            "encestas seguidos antes del primer fallo."
        ),
        scoring=(
            "Cuenta cada canasta lanzada con los dos pies detrás de la línea de 3 puntos, sin "
            "pisarla. Lo que cuenta es dónde están tus pies al despegar: al aterrizar puedes "
            "pisar la línea o la zona. Si pisas la línea al lanzar, ese tiro no cuenta y el "
            "intento termina."
        ),
        attempt_end=(
            "El intento termina con el primer tiro fallado, al pisar la línea al lanzar o si "
            "pasan más de 15 segundos entre un tiro y el siguiente."
        ),
        rules=(
            "Canasta a altura reglamentaria (3,05 m) y línea de 3 puntos marcada (vale la de "
            "cualquier pista).",
            "Puedes recoger tú el balón o que alguien te lo pase.",
            "Puedes lanzar desde cualquier punto detrás de la línea y cambiar de posición.",
        ),
        validation=(
            "Graba en un solo plano, sin cortes, en el que se vean a la vez la canasta, la línea "
            "de 3 puntos y tus pies en cada lanzamiento."
        ),
        technique=(
            "Encuentra tu posición favorita y repítela: pies estables, codo alineado con el aro "
            "y la misma mecánica en cada tiro. Respira entre lanzamientos y no aceleres."
        ),
        warm_up=(
            "5 minutos de movilidad de hombros, muñecas, caderas y tobillos.",
            "Tiros cercanos al aro y aléjate poco a poco hasta la línea de 3 puntos.",
        ),
        safety=(
            "Pista seca, sin obstáculos ni personas en la zona de rebote.",
            "Usa calzado deportivo con buen agarre.",
            *_COMMON_SAFETY,
        ),
        image_path="challenges/triples-seguidos.jpg",
    ),
    ChallengeSeed(
        slug="dominio-de-balon",
        title="Dominio de balón",
        status="published",
        sort_order=20,
        featured_rank=2,
        short_description="¿Cuántos toques seguidos puedes dar sin que caiga?",
        discipline="football",
        difficulty="medium",
        league_eligible=True,
        max_attempts=1,
        entry_cost_coins=100,
        diamonds_min=20,
        diamonds_max=80,
        metric_kind="count",
        better="higher",
        unit_label="toques",
        format=(
            "Mantén el balón en el aire con toques seguidos. Empieza levantándolo del suelo con "
            "el pie o soltándolo desde las manos: el primer toque cuenta como 1."
        ),
        scoring=(
            "Cuenta cada toque con cualquier parte del cuerpo salvo brazos y manos (del hombro "
            "a la punta de los dedos), como en el fútbol."
        ),
        attempt_end=(
            "El intento termina cuando el balón toca el suelo (aunque sea césped) o cualquier "
            "objeto, cuando lo tocas con el brazo o la mano, o al llegar a 10 minutos de "
            "grabación (cuenta lo conseguido hasta ese momento)."
        ),
        rules=(
            "Balón de fútbol de talla 5 (reglamentario).",
            "Cualquier superficie. Si el balón bota en el suelo, el intento termina, aunque sea "
            "en césped.",
            "Puedes moverte libremente mientras el balón siga dentro del plano del vídeo.",
        ),
        validation=(
            "Graba en un solo plano, sin cortes, en el que se vean tu cuerpo entero y el balón "
            "en todo momento. Si el balón sale del plano, los toques fuera de cámara no cuentan."
        ),
        technique=(
            "Toques suaves con el empeine y el tobillo firme. Mantén el balón a la altura de la "
            "cintura y usa muslos y cabeza para recuperar el control cuando se te escape. Si "
            "llegas a los 10 minutos, enhorabuena: es la marca máxima del reto."
        ),
        warm_up=(
            "5 minutos de trote suave y movilidad de tobillos, rodillas y caderas.",
            "Unos toques de prueba con cada pierna.",
        ),
        safety=(
            "Espacio amplio, sin obstáculos, cristales ni tráfico cerca.",
            *_COMMON_SAFETY,
        ),
        image_path="challenges/dominio-de-balon.jpg",
    ),
    ChallengeSeed(
        slug="100-metros",
        title="100 metros",
        status="published",
        sort_order=30,
        featured_rank=3,
        short_description="Tu mejor tiempo en 100 metros lisos.",
        discipline="athletics",
        difficulty="medium",
        # «Solo libre» (2026-12-05, catálogo C2): el vídeo de móvil no da un tiempo fiable para
        # la Liga. Idea futura: vídeo + captura de una app GPS (decisiones-pendientes #11).
        league_eligible=False,
        max_attempts=1,
        entry_cost_coins=150,
        diamonds_min=40,
        diamonds_max=160,
        metric_kind="time",
        better="lower",
        unit_label="segundos",
        format="Corre 100 metros en línea recta lo más rápido que puedas. Gana el menor tiempo.",
        scoring=(
            "El tiempo va desde tu primer movimiento en la salida hasta que tu torso cruza la "
            "línea de meta. Salida de pie o agachado, sin tacos."
        ),
        attempt_end="El intento termina al cruzar la línea de meta.",
        rules=(
            "Pista de atletismo (100 m marcados) o recorrido llano medido con cinta métrica o "
            "rueda de medir. Una medida con el GPS del móvil no vale.",
            "Corre siempre por la misma calle o línea recta, sin atajos.",
        ),
        validation=(
            "Graba sin cortes de forma que se vean la salida y la llegada; lo ideal es una "
            "cámara fija en la línea de meta, en perpendicular, con la salida visible al fondo. "
            "El revisor mide el tiempo con el vídeo, desde tu primer movimiento hasta que el "
            "torso cruza la meta, y lo redondea a la décima. Si no se ven claras la salida y la "
            "llegada, el intento se rechaza."
        ),
        technique=(
            "Sal con el cuerpo inclinado hacia delante y ve irguiéndote en los primeros 20 "
            "metros. Brazos a 90° y relajados; no frenes antes de la línea: termina pasándola."
        ),
        warm_up=(
            "10 minutos de trote suave.",
            "Movilidad dinámica de caderas, rodillas y tobillos (skipping, talones al glúteo).",
            "2 o 3 aceleraciones progresivas de 30 a 50 metros.",
        ),
        safety=(
            "Nunca en la calzada ni con tráfico: usa una pista o una zona cerrada y llana.",
            "Superficie seca y calzado de running.",
            *_COMMON_SAFETY,
        ),
        image_path="challenges/100-metros.jpg",
    ),
    ChallengeSeed(
        slug="dominadas",
        title="Dominadas",
        status="published",
        sort_order=40,
        short_description="El máximo de dominadas seguidas sin bajar de la barra.",
        discipline="strength",
        difficulty="hard",
        league_eligible=True,
        max_attempts=2,
        entry_cost_coins=100,
        diamonds_min=30,
        diamonds_max=120,
        metric_kind="count",
        better="higher",
        unit_label="dominadas",
        format="Haz tantas dominadas seguidas como puedas, sin soltar la barra.",
        scoring=(
            "Una dominada válida empieza colgado con los brazos totalmente estirados, sube hasta "
            "que la barbilla quede por encima de la barra y vuelve a estirar los brazos por "
            "completo. Agarre prono (palmas hacia delante), anchura libre."
        ),
        attempt_end=(
            "El intento termina al soltar la barra o al apoyar los pies en el suelo o en "
            "cualquier soporte."
        ),
        rules=(
            "Sin balanceo ni impulso de piernas (kipping): el cuerpo sube con los brazos.",
            "Sin lastre, bandas elásticas ni ganchos o correas de agarre. Puedes usar magnesio y "
            "guantes normales.",
            "Las repeticiones a medias (sin barbilla por encima o sin estirar los brazos) no "
            "cuentan, pero el intento continúa.",
        ),
        validation=(
            "Graba de lado o en diagonal, sin cortes, con la barra y tu cuerpo entero visibles "
            "para que se vea la extensión completa y la barbilla sobre la barra."
        ),
        technique=(
            "Activa las escápulas antes de tirar, mantén el abdomen firme y las piernas quietas. "
            "Sube exhalando y baja controlando: no te dejes caer."
        ),
        warm_up=(
            "Movilidad de hombros y muñecas con círculos amplios.",
            "Colgarse 10–20 segundos y elevaciones escapulares sin flexionar los codos.",
            "Una serie suave de 2 o 3 dominadas (o con ayuda), dejando descansar después.",
        ),
        safety=(
            "Antes de empezar, comprueba que la barra aguanta tu peso: cuélgate unos segundos con "
            "los pies cerca del suelo.",
            "Usa una barra firme y bien anclada; evita barras de puerta sin fijación comprobada.",
            "Altura suficiente para colgar con los brazos estirados sin tocar el suelo, pero sin "
            "tener que saltar desde muy alto para bajar.",
            "Para si notas dolor en hombros, codos o muñecas.",
            *_COMMON_SAFETY,
        ),
        image_path="challenges/dominadas.jpg",
    ),
    ChallengeSeed(
        slug="tiros-libres-seguidos",
        title="Tiros libres seguidos",
        status="published",
        sort_order=50,
        short_description="¿Cuántos tiros libres encadenas sin fallar?",
        discipline="basketball",
        difficulty="medium",
        league_eligible=True,
        max_attempts=2,
        entry_cost_coins=100,
        diamonds_min=30,
        diamonds_max=120,
        metric_kind="count",
        better="higher",
        unit_label="tiros libres",
        format=(
            "Lanza tiros libres uno tras otro desde la línea de tiro libre. Cuenta cuántos "
            "encestas seguidos antes del primer fallo."
        ),
        scoring=(
            "Cuenta cada canasta lanzada con los pies detrás de la línea de tiro libre, sin "
            "pisarla hasta que el balón toque el aro o entre."
        ),
        attempt_end=(
            "El intento termina con el primer tiro fallado, al pisar la línea antes de que el "
            "balón toque el aro o si pasan más de 15 segundos entre un tiro y el siguiente."
        ),
        rules=(
            "Canasta a altura reglamentaria (3,05 m).",
            "Línea de tiro libre a 4,60 m del tablero (5,80 m desde la línea de fondo). Si tu "
            "pista no la tiene, márcala a esa distancia.",
            "Puedes recoger tú el balón o que alguien te lo pase.",
        ),
        validation=(
            "Graba en un solo plano, sin cortes, en el que se vean a la vez la canasta, la línea "
            "de tiro libre y tus pies en cada lanzamiento."
        ),
        technique=(
            "Repite la misma rutina antes de cada tiro: pies a la anchura de los hombros, un par "
            "de botes, respiración y la misma mecánica. Termina el gesto con la muñeca relajada "
            "y no aceleres entre tiros."
        ),
        warm_up=(
            "5 minutos de movilidad de hombros, muñecas, caderas y tobillos.",
            "Tiros cercanos al aro y aléjate poco a poco hasta la línea de tiro libre.",
        ),
        safety=(
            "Pista seca, sin obstáculos ni personas en la zona de rebote.",
            "Usa calzado deportivo con buen agarre.",
            *_COMMON_SAFETY,
        ),
        image_path="challenges/tiros-libres-seguidos.jpg",
    ),
    ChallengeSeed(
        slug="flexiones-1-minuto",
        title="Flexiones 1 minuto",
        status="published",
        sort_order=60,
        short_description="Máximo número de flexiones en 1 minuto.",
        discipline="strength",
        difficulty="easy",
        league_eligible=True,
        max_attempts=2,
        entry_cost_coins=150,
        diamonds_min=30,
        diamonds_max=120,
        metric_kind="count",
        better="higher",
        unit_label="flexiones",
        time_limit_seconds=60,
        format="Haz todas las flexiones que puedas en 60 segundos.",
        scoring=(
            "Una flexión válida empieza con los brazos estirados y el cuerpo recto de la cabeza "
            "a los talones, baja hasta que los codos formen como mucho un ángulo de 90° y vuelve "
            "a estirar los brazos por completo. Solo apoyas manos y puntas de los pies."
        ),
        attempt_end=(
            "El intento termina a los 60 segundos. Puedes parar a descansar cuando quieras: "
            "cuentan todas las flexiones válidas que hagas en ese minuto, tú decides cómo "
            "gestionarte."
        ),
        rules=(
            "Manos a la anchura de los hombros, más o menos.",
            "Las flexiones con la cadera hundida o elevada, o sin llegar abajo o arriba, no "
            "cuentan, pero el tiempo sigue corriendo.",
        ),
        validation=(
            "Graba de perfil, sin cortes, con el cuerpo entero visible para que se vean la "
            "línea del cuerpo y el ángulo de los codos. El minuto empieza con la primera "
            "flexión. Si puedes, ten un cronómetro visible en el vídeo; si no, el revisor cuenta "
            "los 60 segundos desde la primera bajada."
        ),
        technique=(
            "Abdomen y glúteos apretados para mantener el cuerpo recto. Codos a unos 45° del "
            "tronco, no abiertos en cruz. Marca un ritmo que puedas sostener los 60 segundos."
        ),
        warm_up=(
            "Movilidad de hombros, muñecas y codos.",
            "Plancha de 20–30 segundos y unas pocas flexiones suaves.",
        ),
        safety=(
            "Superficie firme y que no resbale; si te molestan las muñecas, usa una esterilla.",
            "Para si notas dolor en muñecas, hombros o zona lumbar.",
            *_COMMON_SAFETY,
        ),
        image_path="challenges/flexiones-1-minuto.jpg",
    ),
    ChallengeSeed(
        slug="precision",
        title="Precisión",
        # Nunca se publicó y la sustituye «Tiros libres seguidos» (P3). Queda como borrador oculto:
        # la BD exige el contenido completo para archivar, y un borrador ya no existe para el
        # cliente (404). Se mantiene en el seed para no dejar una fila huérfana sin dueño.
        status="draft",
        sort_order=900,
    ),
)
