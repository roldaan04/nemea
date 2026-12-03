import { render, screen, userEvent } from '@testing-library/react-native';

import { toApiError } from '@/shared/api/errors';

import { groupPreview, mutation } from '../__fixtures__/social';
import { useGroupPreview, useJoinGroup } from '../api';
import { JoinGroupScreen } from './JoinGroupScreen';

const mockRouter = { replace: jest.fn(), back: jest.fn(), canGoBack: jest.fn(() => false) };
jest.mock('expo-router', () => ({
  useRouter: () => mockRouter,
  useLocalSearchParams: () => ({ code: 'ABCD2345' }),
}));
jest.mock('../api', () => ({ useGroupPreview: jest.fn(), useJoinGroup: jest.fn() }));

function givenPreview(overrides: Record<string, unknown>) {
  jest.mocked(useGroupPreview).mockReturnValue({
    isPending: false,
    isError: false,
    data: undefined,
    error: null,
    refetch: jest.fn(),
    ...overrides,
  } as never);
}

let join: { mutate: jest.Mock };
beforeEach(() => {
  jest.clearAllMocks();
  join = mutation() as unknown as { mutate: jest.Mock };
  jest.mocked(useJoinGroup).mockReturnValue(join as never);
});

describe('JoinGroupScreen', () => {
  it('carga', async () => {
    givenPreview({ isPending: true });
    await render(<JoinGroupScreen />);

    expect(screen.getByLabelText('Cargando invitación')).toBeOnTheScreen();
  });

  it('código no válido: lo explica y lleva a tus grupos', async () => {
    const u = userEvent.setup();
    givenPreview({
      isError: true,
      error: toApiError(404, { code: 'invite_not_found', message: 'x', details: null }),
    });
    await render(<JoinGroupScreen />);

    expect(screen.getByText('Código no válido')).toBeOnTheScreen();
    await u.press(screen.getByRole('button', { name: 'Ver mis grupos' }));
    expect(mockRouter.replace).toHaveBeenCalledWith('/friends?tab=groups');
  });

  it('error de red: reintentar', async () => {
    const u = userEvent.setup();
    const refetch = jest.fn();
    givenPreview({
      isError: true,
      refetch,
      error: toApiError(0, { code: 'network_error', message: 'x', details: null }),
    });
    await render(<JoinGroupScreen />);

    await u.press(screen.getByRole('button', { name: 'Reintentar' }));
    expect(refetch).toHaveBeenCalledTimes(1);
  });

  it('vista previa y «Unirme» abre el grupo', async () => {
    const u = userEvent.setup();
    givenPreview({ data: groupPreview() });
    join.mutate.mockImplementation((_code, options: { onSuccess: (d: { id: string }) => void }) =>
      options.onSuccess({ id: 'g1' }),
    );
    await render(<JoinGroupScreen />);

    expect(screen.getByText('Los del barrio')).toBeOnTheScreen();
    expect(screen.getByText(/Creado por @ana · 4 de 50 miembros/)).toBeOnTheScreen();
    await u.press(screen.getByRole('button', { name: 'Unirme al grupo' }));

    expect(join.mutate).toHaveBeenCalledWith('ABCD2345', expect.anything());
    expect(mockRouter.replace).toHaveBeenCalledWith({
      pathname: '/groups/[id]',
      params: { id: 'g1' },
    });
  });

  it('grupo completo: no deja unirse', async () => {
    givenPreview({ data: groupPreview({ member_count: 50 }) });
    await render(<JoinGroupScreen />);

    expect(screen.getByRole('button', { name: 'Grupo completo' })).toBeDisabled();
  });

  it('si ya eres miembro, lleva al grupo', async () => {
    const u = userEvent.setup();
    givenPreview({ data: groupPreview({ is_member: true }) });
    await render(<JoinGroupScreen />);

    await u.press(screen.getByRole('button', { name: 'Ver grupo' }));
    expect(join.mutate).not.toHaveBeenCalled();
    expect(mockRouter.replace).toHaveBeenCalled();
  });
});
