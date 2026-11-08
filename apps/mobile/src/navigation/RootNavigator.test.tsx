import { render, screen, userEvent } from '@testing-library/react-native';

import { signOut } from '@/features/auth/authService';

import { RootNavigator } from './AppRoot';

const mockRetry = jest.fn();
jest.mock('./appGate', () => ({ useAppGate: () => ({ gate: 'error', retry: mockRetry }) }));
jest.mock('@/features/auth/authService', () => ({ signOut: jest.fn(async () => undefined) }));
// El splash animado tiene su propio test: aquí termina al instante.
jest.mock('./LoadingSplash', () => {
  const { useEffect } = jest.requireActual('react');
  return {
    LoadingSplash: ({ onIntroFinished }: { onIntroFinished?: () => void }) => {
      useEffect(() => onIntroFinished?.(), [onIntroFinished]);
      return null;
    },
  };
});

describe('RootNavigator · error al cargar el perfil', () => {
  beforeEach(() => jest.clearAllMocks());

  it('permite reintentar', async () => {
    const user = userEvent.setup();
    await render(<RootNavigator />);

    await user.press(screen.getByRole('button', { name: 'Reintentar' }));

    expect(mockRetry).toHaveBeenCalled();
  });

  it('permite cerrar sesión para no quedarse atrapado', async () => {
    // Regresión (auditoría I4): la pantalla solo ofrecía reintentar.
    const user = userEvent.setup();
    await render(<RootNavigator />);

    await user.press(screen.getByRole('button', { name: 'Cerrar sesión' }));

    expect(signOut).toHaveBeenCalled();
  });
});
