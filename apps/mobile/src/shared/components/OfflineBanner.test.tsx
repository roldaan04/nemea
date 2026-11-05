import { useNetInfo } from '@react-native-community/netinfo';
import { render, screen } from '@testing-library/react-native';

import { OfflineBanner } from './OfflineBanner';

jest.mock('@react-native-community/netinfo', () => ({ useNetInfo: jest.fn() }));
jest.mock('react-native-safe-area-context', () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));

const mockedUseNetInfo = jest.mocked(useNetInfo);
const MESSAGE = 'Sin conexión. Revisa tu red.';

describe('OfflineBanner', () => {
  it.each([
    [true, false],
    [null, false], // estado aún desconocido: sin parpadeos al arrancar
    [false, true],
  ])('isConnected=%p → visible=%p', async (isConnected, visible) => {
    mockedUseNetInfo.mockReturnValue({ isConnected } as ReturnType<typeof useNetInfo>);

    await render(<OfflineBanner />);

    if (visible) expect(screen.getByText(MESSAGE)).toBeOnTheScreen();
    else expect(screen.queryByText(MESSAGE)).not.toBeOnTheScreen();
  });
});
