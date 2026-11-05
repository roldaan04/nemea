import { render, screen } from '@testing-library/react-native';

import { NBSP } from '@/shared/util/format';

import { BalancePill } from './BalancePill';

// Se conserva para la Fase 5 (Inicio la oculta hasta que la API tenga saldos).
describe('BalancePill', () => {
  it('anuncia ambos saldos con su unidad', async () => {
    await render(<BalancePill coins={1320} diamonds={48} />);

    expect(screen.getByLabelText(`1.320${NBSP}monedas, 48${NBSP}diamantes`)).toBeOnTheScreen();
  });
});
