export type LogoProps = {
  /** Ancho en dp; el alto se deriva de la proporción del logo. */
  width: number;
  /**
   * `true` cuando el logo acompaña a un texto que ya nombra la marca: se oculta a los lectores
   * de pantalla para no anunciarla dos veces.
   */
  decorative?: boolean;
};
