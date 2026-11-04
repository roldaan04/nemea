import Svg, { G, Path, Polygon } from 'react-native-svg';

import { colors } from '@/shared/theme';

import { logoAccessibility } from './a11y';
import { wordmark } from './logoPaths';
import type { LogoProps } from './types';

/**
 * Wordmark «NEMEΛ»: "NEME" en `text` y la Λ en `primary`. Vector trazado en Sora, así que no
 * depende de la carga de fuentes. El viewBox ya incluye el margen de respeto del logo.
 */
export function Wordmark({ width, decorative }: LogoProps) {
  const height = (width * wordmark.height) / wordmark.width;
  return (
    <Svg
      width={width}
      height={height}
      viewBox={wordmark.viewBox}
      {...logoAccessibility(decorative)}
    >
      <G transform={wordmark.transform}>
        <Path d={wordmark.letters} fill={colors.text} />
        <Polygon points={wordmark.lambdaPoints} fill={colors.primary} />
      </G>
    </Svg>
  );
}
