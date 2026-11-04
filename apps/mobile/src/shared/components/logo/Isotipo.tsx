import Svg, { G, Path } from 'react-native-svg';

import { colors } from '@/shared/theme';

import { logoAccessibility } from './a11y';
import { isotipo } from './logoPaths';
import type { LogoProps } from './types';

function LaurelBranch() {
  return (
    <>
      <Path
        d={isotipo.laurelStem}
        fill="none"
        stroke={colors.text}
        strokeWidth={isotipo.laurelStemWidth}
        strokeLinecap="round"
      />
      <G fill={colors.text}>
        {isotipo.laurelLeaves.map((leaf) => (
          <Path key={leaf.transform} transform={leaf.transform} d={leaf.d} />
        ))}
      </G>
    </>
  );
}

/**
 * Isotipo «Corona» (laurel + Λ), versión sobre oscuro. Uso restringido (nemea-design §8):
 * splash, login y piezas compartibles; no en cada pantalla. Mínimo 32 dp: por debajo, `Lambda`.
 */
export function Isotipo({ width, decorative }: LogoProps) {
  const height = (width * isotipo.height) / isotipo.width;
  return (
    <Svg width={width} height={height} viewBox={isotipo.viewBox} {...logoAccessibility(decorative)}>
      <G transform={isotipo.rootTransform}>
        <LaurelBranch />
        <G transform={isotipo.mirrorTransform}>
          <LaurelBranch />
        </G>
        <Path
          d={isotipo.lambda}
          fill="none"
          stroke={colors.primary}
          strokeWidth={isotipo.lambdaWidth}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </G>
    </Svg>
  );
}
