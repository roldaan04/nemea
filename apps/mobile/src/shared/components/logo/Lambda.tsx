import Svg, { G, Path } from 'react-native-svg';

import { colors } from '@/shared/theme';

import { logoAccessibility } from './a11y';
import { lambda } from './logoPaths';
import type { LogoProps } from './types';

/** Λ sola en `primary`: tamaños < 32 dp, favicon y marcas de agua discretas. */
export function Lambda({ width, decorative }: LogoProps) {
  return (
    <Svg width={width} height={width} viewBox={lambda.viewBox} {...logoAccessibility(decorative)}>
      <G transform={lambda.transform}>
        <Path
          d={lambda.d}
          fill="none"
          stroke={colors.primary}
          strokeWidth={lambda.strokeWidth}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </G>
    </Svg>
  );
}
