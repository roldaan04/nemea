import { render, screen, userEvent } from '@testing-library/react-native';

import { challengeDetail } from '@/features/challenges/__fixtures__/challenges';

import {
  availability,
  participation,
  participationInProgress,
} from '../__fixtures__/participations';
import { useChallengeAvailability, useCreateParticipation } from '../api';
import { StartChallengeFooter } from './StartChallengeFooter';

const mockRouter = { push: jest.fn() };
jest.mock('expo-router', () => ({ useRouter: () => mockRouter }));
jest.mock('../api', () => ({
  useChallengeAvailability: jest.fn(),
  useCreateParticipation: jest.fn(),
}));

const mockMutate = jest.fn();

function givenAvailability(overrides: Record<string, unknown>) {
  jest.mocked(useChallengeAvailability).mockReturnValue({
    isPending: false,
    isError: false,
    data: undefined,
    refetch: jest.fn(),
    ...overrides,
  } as never);
}

beforeEach(() => {
  jest.clearAllMocks();
  jest.mocked(useCreateParticipation).mockReturnValue({
    mutate: mockMutate,
    isPending: false,
    isError: false,
    error: null,
  } as never);
});

describe('StartChallengeFooter', () => {
  it('con un intento en curso ofrece siempre «Continuar intento»', async () => {
    const user = userEvent.setup();
    const current = participationInProgress();
    givenAvailability({ data: availability({ open_participations: [current] }) });

    await render(<StartChallengeFooter challenge={challengeDetail()} />);
    await user.press(screen.getByRole('button', { name: 'Continuar intento' }));

    expect(mockRouter.push).toHaveBeenCalledWith({
      pathname: '/participations/[id]',
      params: { id: current.id },
    });
    // Un solo primario: empezar otra modalidad queda como secundario.
    expect(screen.getByRole('button', { name: 'Empezar en otra modalidad' })).toBeOnTheScreen();
  });

  it('con una participación abierta sin intento en curso ofrece «Continuar reto»', async () => {
    givenAvailability({
      data: availability({
        open_participations: [participation()],
        league: { available: false, reason: 'already_used_this_week' },
        free: { available: false, reason: 'participation_active' },
      }),
    });

    await render(<StartChallengeFooter challenge={challengeDetail()} />);

    expect(screen.getByRole('button', { name: 'Continuar reto' })).toBeOnTheScreen();
    expect(screen.queryByRole('button', { name: /Empezar en otra/ })).not.toBeOnTheScreen();
  });

  it('«Comenzar reto» abre la confirmación con calentamiento y seguridad', async () => {
    const user = userEvent.setup();
    givenAvailability({ data: availability() });

    await render(<StartChallengeFooter challenge={challengeDetail()} />);
    await user.press(screen.getByRole('button', { name: 'Comenzar reto' }));

    expect(screen.getByRole('header', { name: '¿Cómo quieres jugarlo?' })).toBeOnTheScreen();
    expect(screen.getByRole('header', { name: 'Seguridad' })).toBeOnTheScreen();
  });

  it('sin huecos ni Libre posible, el botón se desactiva y explica el motivo', async () => {
    givenAvailability({
      data: availability({
        league: { available: false, reason: 'slots_exhausted' },
        free: { available: false, reason: 'challenge_unavailable' },
        league_slots_used: 3,
      }),
    });

    await render(<StartChallengeFooter challenge={challengeDetail()} />);

    expect(screen.getByRole('button', { name: 'Comenzar reto' })).toBeDisabled();
    expect(screen.getByText(/Has usado tus 3 retos de Liga de esta semana/)).toBeOnTheScreen();
  });

  it('si no se puede comprobar la disponibilidad, permite reintentar', async () => {
    const user = userEvent.setup();
    const refetch = jest.fn();
    givenAvailability({ isError: true, refetch });

    await render(<StartChallengeFooter challenge={challengeDetail()} />);
    await user.press(screen.getByRole('button', { name: 'Reintentar' }));

    expect(refetch).toHaveBeenCalledTimes(1);
  });
});
