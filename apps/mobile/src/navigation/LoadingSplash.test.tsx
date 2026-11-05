import { render, screen, waitFor } from '@testing-library/react-native';

import { useReduceMotion } from '@/shared/hooks/useReduceMotion';

import { LoadingSplash } from './LoadingSplash';

jest.mock('@/shared/hooks/useReduceMotion', () => ({ useReduceMotion: jest.fn() }));

describe('LoadingSplash', () => {
  it('muestra isotipo, wordmark y slogan anunciados como carga', async () => {
    jest.mocked(useReduceMotion).mockReturnValue(true);

    await render(<LoadingSplash />);

    expect(screen.getByLabelText('Cargando')).toBeOnTheScreen();
  });

  it('con «reducir movimiento» termina la entrada al instante', async () => {
    jest.mocked(useReduceMotion).mockReturnValue(true);
    const onIntroFinished = jest.fn();

    await render(<LoadingSplash onIntroFinished={onIntroFinished} />);

    expect(onIntroFinished).toHaveBeenCalledTimes(1);
  });

  it('sin «reducir movimiento» avisa al acabar la animación', async () => {
    jest.mocked(useReduceMotion).mockReturnValue(false);
    const onIntroFinished = jest.fn();

    await render(<LoadingSplash onIntroFinished={onIntroFinished} />);

    await waitFor(() => expect(onIntroFinished).toHaveBeenCalledTimes(1), { timeout: 3000 });
  });
});
