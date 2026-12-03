import { render, screen } from '@testing-library/react-native';

import { ApiError } from '@/shared/api/errors';

import { movement, wallet } from '../__fixtures__/wallet';
import { useMovements, useWallet } from '../api';
import { WalletScreen } from './WalletScreen';

jest.mock('expo-router', () => ({
  useRouter: () => ({ back: jest.fn(), canGoBack: () => true, replace: jest.fn() }),
}));
jest.mock('../api', () => ({ useWallet: jest.fn(), useMovements: jest.fn() }));

const offline = new ApiError(0, { code: 'network_error', message: 'x' });
const query = (overrides: Record<string, unknown>) =>
  ({
    data: undefined,
    isPending: false,
    isError: false,
    isRefetching: false,
    refetch: jest.fn(),
    hasNextPage: false,
    isFetchingNextPage: false,
    fetchNextPage: jest.fn(),
    ...overrides,
  }) as never;

describe('WalletScreen', () => {
  it('saldos, bonus de Liga y movimientos', async () => {
    jest.mocked(useWallet).mockReturnValue(query({ data: wallet() }));
    jest.mocked(useMovements).mockReturnValue(
      query({
        data: [
          movement(),
          movement({
            id: '30000000-0000-4000-8000-000000000002',
            asset: 'coins_league_bonus',
            delta: -150,
            reason: 'league_entry',
            challenge_title: 'Triples seguidos',
          }),
        ],
      }),
    );

    await render(<WalletScreen />);

    expect(screen.getByRole('header', { name: 'Monedero' })).toBeOnTheScreen();
    expect(screen.getByLabelText(/1\.240.monedas/)).toBeOnTheScreen();
    expect(screen.getByLabelText(/Bonus de Liga: te quedan 300 de 450/)).toBeOnTheScreen();
    expect(screen.getByLabelText(/Entrada de Liga, Triples seguidos/)).toBeOnTheScreen();
  });

  it('cargando: skeleton accesible', async () => {
    jest.mocked(useWallet).mockReturnValue(query({ isPending: true }));
    jest.mocked(useMovements).mockReturnValue(query({ isPending: true }));

    await render(<WalletScreen />);

    expect(screen.getByLabelText('Cargando tu monedero')).toBeOnTheScreen();
  });

  it('si la primera carga falla, muestra el error', async () => {
    jest.mocked(useWallet).mockReturnValue(query({ isError: true, error: offline }));
    jest.mocked(useMovements).mockReturnValue(query({}));

    await render(<WalletScreen />);

    expect(screen.getByTestId('error-state')).toBeOnTheScreen();
  });
});
