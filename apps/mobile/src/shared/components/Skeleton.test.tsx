import { render, screen } from '@testing-library/react-native';
import { Animated } from 'react-native';

import { useReduceMotion } from '@/shared/hooks/useReduceMotion';

import { Skeleton } from './Skeleton';

jest.mock('@/shared/hooks/useReduceMotion', () => ({ useReduceMotion: jest.fn() }));

const mockedReduceMotion = jest.mocked(useReduceMotion);

describe('Skeleton', () => {
  let loopSpy: jest.SpyInstance;

  beforeEach(() => {
    loopSpy = jest.spyOn(Animated, 'loop');
  });

  afterEach(() => jest.restoreAllMocks());

  it('pulsa cuando el sistema no pide reducir movimiento', async () => {
    mockedReduceMotion.mockReturnValue(false);

    await render(<Skeleton width={120} height={16} />);

    expect(loopSpy).toHaveBeenCalledTimes(1);
  });

  it('queda estático con «reducir movimiento» activo', async () => {
    mockedReduceMotion.mockReturnValue(true);

    await render(<Skeleton width={120} height={16} />);

    expect(loopSpy).not.toHaveBeenCalled();
  });

  it('es decorativo: oculto para lectores de pantalla', async () => {
    mockedReduceMotion.mockReturnValue(false);

    await render(<Skeleton width="100%" height={16} />);

    // Las consultas por defecto excluyen lo oculto a la accesibilidad: no debe encontrarse.
    expect(screen.queryByTestId('skeleton')).not.toBeOnTheScreen();
    expect(screen.getByTestId('skeleton', { includeHiddenElements: true })).toBeOnTheScreen();
  });
});
