import type { AccessibilityProps } from 'react-native';

import { APP_NAME } from '@/shared/brand';

/** Props de accesibilidad comunes a los logos: imagen con nombre de marca, u oculto si decora. */
export function logoAccessibility(decorative: boolean | undefined): AccessibilityProps {
  if (decorative) {
    return {
      accessible: false,
      accessibilityElementsHidden: true,
      importantForAccessibility: 'no-hide-descendants',
    };
  }
  return { accessible: true, accessibilityRole: 'image', accessibilityLabel: APP_NAME };
}
