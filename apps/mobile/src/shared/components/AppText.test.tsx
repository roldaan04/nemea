import { render, screen } from '@testing-library/react-native';

import { colors, typography } from '@/shared/theme';

import { AppText } from './AppText';

describe('AppText', () => {
  it('aplica variante y color desde los tokens', async () => {
    await render(
      <AppText variant="h1" color="primary">
        Ranking
      </AppText>,
    );

    expect(screen.getByText('Ranking')).toHaveStyle({
      fontFamily: typography.h1.fontFamily,
      fontSize: typography.h1.fontSize,
      color: colors.primary,
    });
  });

  it('usa cifras tabulares cuando se pide', async () => {
    await render(<AppText tabular>1.240</AppText>);
    expect(screen.getByText('1.240')).toHaveStyle({ fontVariant: ['tabular-nums'] });
  });
});
