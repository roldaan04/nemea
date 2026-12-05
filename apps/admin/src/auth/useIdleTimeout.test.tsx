import { fireEvent, renderHook } from '@testing-library/react';

import { useIdleTimeout } from './useIdleTimeout';

describe('useIdleTimeout', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('avisa tras el tiempo sin actividad y la actividad lo reinicia', () => {
    const onIdle = vi.fn();
    renderHook(() => useIdleTimeout(true, 1000, onIdle));
    vi.advanceTimersByTime(900);
    fireEvent.keyDown(window);
    vi.advanceTimersByTime(900);
    expect(onIdle).not.toHaveBeenCalled();
    vi.advanceTimersByTime(200);
    expect(onIdle).toHaveBeenCalledTimes(1);
  });

  it('no hace nada sin sesión', () => {
    const onIdle = vi.fn();
    renderHook(() => useIdleTimeout(false, 1000, onIdle));
    vi.advanceTimersByTime(5000);
    expect(onIdle).not.toHaveBeenCalled();
  });
});
