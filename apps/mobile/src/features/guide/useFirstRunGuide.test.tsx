import { act, renderHook, waitFor } from '@testing-library/react-native';

import { dismissFirstRun, isFirstRunDismissed } from './firstRun';
import { useFirstRunGuide } from './useFirstRunGuide';

let mockDismissed = false;
jest.mock('./firstRun', () => ({
  isFirstRunDismissed: jest.fn(async () => mockDismissed),
  dismissFirstRun: jest.fn(async () => undefined),
}));

describe('useFirstRunGuide', () => {
  it('solo se ve si no ha jugado y no la cerró', async () => {
    mockDismissed = false;
    const { result, rerender } = await renderHook(
      ({ played }: { played: boolean | null }) => useFirstRunGuide(played),
      { initialProps: { played: null } },
    );
    await waitFor(() => expect(isFirstRunDismissed).toHaveBeenCalled());
    expect(result.current.visible).toBe(false);
    await rerender({ played: false });
    await waitFor(() => expect(result.current.visible).toBe(true));
    await rerender({ played: true });
    expect(result.current.visible).toBe(false);
  });

  it('cerrarla la oculta y lo recuerda', async () => {
    mockDismissed = false;
    const { result } = await renderHook(() => useFirstRunGuide(false));
    await waitFor(() => expect(result.current.visible).toBe(true));
    await act(async () => result.current.dismiss());
    await waitFor(() => expect(result.current.visible).toBe(false));
    expect(dismissFirstRun).toHaveBeenCalled();
  });

  it('no aparece si ya la cerró en este dispositivo', async () => {
    mockDismissed = true;
    const { result } = await renderHook(() => useFirstRunGuide(false));
    await waitFor(() => expect(isFirstRunDismissed).toHaveBeenCalled());
    expect(result.current.visible).toBe(false);
  });
});
