import { render, screen } from '@testing-library/react-native';
import { Text } from 'react-native';

import { PendingLinkHandler } from '@/features/social/PendingLinkHandler';
import { usePendingLink } from '@/features/social/pendingLink';

import { useAppGate, type AppGate } from './appGate';
import { LinkGate } from './LinkGate';

const mockPush = jest.fn();
jest.mock('expo-router', () => {
  const { Text: MockText } = jest.requireActual<typeof import('react-native')>('react-native');
  return {
    useRouter: () => ({ push: mockPush }),
    Redirect: ({ href }: { href: string }) => <MockText>{`redirect:${href}`}</MockText>,
  };
});
jest.mock('./appGate', () => ({ useAppGate: jest.fn() }));

function givenGate(gate: AppGate) {
  jest.mocked(useAppGate).mockReturnValue({ gate, retry: jest.fn() });
}

beforeEach(() => {
  jest.clearAllMocks();
  usePendingLink.setState({ path: null });
});

describe('LinkGate', () => {
  it('con la app lista muestra la pantalla del enlace', async () => {
    givenGate('ready');
    await render(
      <LinkGate path="/join/ABCD2345">
        <Text>Unirse</Text>
      </LinkGate>,
    );

    expect(screen.getByText('Unirse')).toBeOnTheScreen();
    expect(usePendingLink.getState().path).toBeNull();
  });

  it.each([
    ['signedOut', '/welcome'],
    ['needsProfile', '/create-profile'],
  ] as const)('%s: guarda el enlace y lleva a %s', async (gate, href) => {
    givenGate(gate);
    await render(
      <LinkGate path="/invite/ABCD2345">
        <Text>Invitación</Text>
      </LinkGate>,
    );

    expect(screen.getByText(`redirect:${href}`)).toBeOnTheScreen();
    expect(usePendingLink.getState().path).toBe('/invite/ABCD2345');
  });
});

describe('PendingLinkHandler', () => {
  it('abre el enlace guardado solo cuando la app está lista, una vez', async () => {
    usePendingLink.getState().remember('/join/ABCD2345');
    const { rerender } = await render(<PendingLinkHandler ready={false} />);
    expect(mockPush).not.toHaveBeenCalled();

    await rerender(<PendingLinkHandler ready />);

    expect(mockPush).toHaveBeenCalledWith('/join/ABCD2345');
    expect(usePendingLink.getState().path).toBeNull();
    await rerender(<PendingLinkHandler ready />);
    expect(mockPush).toHaveBeenCalledTimes(1);
  });
});
