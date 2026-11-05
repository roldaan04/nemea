import { render, screen } from '@testing-library/react-native';

import { NBSP } from '@/shared/util/format';

import { Chip, type ChipProps } from './Chip';

describe('Chip', () => {
  it.each<[ChipProps, string, string]>([
    [{ kind: 'league' }, 'Liga', 'Reto de Liga'],
    [{ kind: 'free' }, 'Libre', 'Reto Libre'],
    [{ kind: 'soloFree' }, 'Solo libre', 'Reto solo libre'],
    [{ kind: 'attempts', count: 2 }, `2${NBSP}intentos`, `2${NBSP}intentos`],
    [{ kind: 'attempts', count: 1 }, `1${NBSP}intento`, `1${NBSP}intento`],
    [{ kind: 'cost', coins: 1500 }, '1.500', `Coste: 1.500${NBSP}monedas`],
    [{ kind: 'rewardDiamonds', min: 50, max: 200 }, '50–200', 'Recompensa: de 50 a 200 diamantes'],
    [{ kind: 'percentile', percent: 1 }, `Top 1${NBSP}%`, 'Top 1 por ciento'],
  ])('%o muestra "%s" y se lee "%s"', async (props, visible, spoken) => {
    await render(<Chip {...props} />);

    expect(screen.getByText(visible)).toBeOnTheScreen();
    expect(screen.getByLabelText(spoken)).toBeOnTheScreen();
  });

  it('no es pulsable (es informativo)', async () => {
    await render(<Chip kind="league" />);
    expect(screen.queryByRole('button')).not.toBeOnTheScreen();
  });
});
