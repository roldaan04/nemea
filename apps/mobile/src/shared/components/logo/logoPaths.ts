/**
 * Geometría de los logos de NEMEA, copiada literalmente de los SVG maestros
 * (`assets/brand/svg/*.svg`, exportados de `docs/brand/logos/`). Los colores NO están aquí:
 * los aplican los componentes desde los tokens.
 *
 * `logoPaths.test.ts` verifica que cada valor sigue existiendo en su SVG de origen: si se
 * reexporta el pack, el test avisa de que hay que actualizar este archivo.
 */

/** Isotipo «Corona»: dos ramas de laurel (una reflejada) y la Λ. viewBox 686×520. */
export const isotipo = {
  viewBox: '0 0 686 520',
  width: 686,
  height: 520,
  rootTransform: 'translate(60.0 60.0) scale(0.88496) translate(-60 -52)',
  mirrorTransform: 'translate(758 0) scale(-1 1)',
  laurelStem: 'M150 92 C96 215 104 380 268 478',
  laurelStemWidth: 22,
  laurelLeaves: [
    {
      transform: 'translate(135.8 130.1) rotate(249.3)',
      d: 'M0 0 C15.5 -20.0 46.5 -20.0 62.0 0 C46.5 20.0 15.5 20.0 0 0Z',
    },
    {
      transform: 'translate(120.7 211.1) rotate(233.4)',
      d: 'M0 0 C16.5 -21.0 49.5 -21.0 66.0 0 C49.5 21.0 16.5 21.0 0 0Z',
    },
    {
      transform: 'translate(129.3 302.6) rotate(213.3)',
      d: 'M0 0 C16.0 -21.0 48.0 -21.0 64.0 0 C48.0 21.0 16.0 21.0 0 0Z',
    },
    {
      transform: 'translate(164.9 382.3) rotate(190.5)',
      d: 'M0 0 C14.5 -19.0 43.5 -19.0 58.0 0 C43.5 19.0 14.5 19.0 0 0Z',
    },
    {
      transform: 'translate(125.8 170.0) rotate(320.6)',
      d: 'M0 0 C13.5 -18.0 40.5 -18.0 54.0 0 C40.5 18.0 13.5 18.0 0 0Z',
    },
    {
      transform: 'translate(121.7 261.1) rotate(306.0)',
      d: 'M0 0 C14.5 -19.0 43.5 -19.0 58.0 0 C43.5 19.0 14.5 19.0 0 0Z',
    },
    {
      transform: 'translate(145.3 347.2) rotate(289.2)',
      d: 'M0 0 C13.0 -18.0 39.0 -18.0 52.0 0 C39.0 18.0 13.0 18.0 0 0Z',
    },
  ],
  lambda: 'M262 362 L379 104 L496 362',
  lambdaWidth: 64,
} as const;

/** Λ sola (isotipo simple): para tamaños < 32 dp. viewBox 512×512. */
export const lambda = {
  viewBox: '0 0 512 512',
  width: 512,
  height: 512,
  transform: 'translate(-117.6 26.3) scale(0.9858)',
  d: 'M262 362 L379 104 L496 362',
  strokeWidth: 64,
} as const;

/** Wordmark «NEMEΛ» trazado en Sora (no depende de la fuente). viewBox 1335×320. */
export const wordmark = {
  viewBox: '0 0 1335 320',
  width: 1335,
  height: 320,
  transform: 'translate(60.0 260.0) scale(0.27397)',
  letters:
    'M82.0 0.0V-730.0H351.0L626.0 -133.0H640.0V-730.0H794.0V0.0H523.0L248.0 -597.0H234.0V0.0Z M1118.0 0.0V-730.0H1570.0V-594.0H1278.0V-439.0H1554.0V-303.0H1278.0V-136.0H1577.0V0.0Z M1872.0 0.0V-730.0H2098.0L2265.0 -320.0H2284.0L2449.0 -730.0H2679.0V0.0H2517.0V-565.0L2347.0 -148.0H2191.0L2022.0 -560.0V0.0Z M3003.0 0.0V-730.0H3455.0V-594.0H3163.0V-439.0H3439.0V-303.0H3163.0V-136.0H3462.0V0.0Z',
  lambdaPoints: '3675.0,0 3975.0,-730 4135.0,-730 4435.0,0 4263.0,0 4055.0,-505 3847.0,0',
} as const;
