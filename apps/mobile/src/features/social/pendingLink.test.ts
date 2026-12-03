import { usePendingLink } from './pendingLink';

beforeEach(() => usePendingLink.setState({ path: null }));

describe('usePendingLink', () => {
  it('recuerda el enlace y lo entrega una sola vez', () => {
    usePendingLink.getState().remember('/join/ABCD2345');

    expect(usePendingLink.getState().take()).toBe('/join/ABCD2345');
    expect(usePendingLink.getState().take()).toBeNull();
  });

  it('un enlace nuevo sustituye al anterior', () => {
    usePendingLink.getState().remember('/join/AAAA1111');
    usePendingLink.getState().remember('/invite/BBBB2222');

    expect(usePendingLink.getState().take()).toBe('/invite/BBBB2222');
  });
});
