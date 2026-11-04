import { render, screen } from '@testing-library/react-native';

import { APP_NAME } from '@/shared/brand';

import { Isotipo, Lambda, Wordmark } from '.';

describe.each([
  ['Isotipo', Isotipo],
  ['Lambda', Lambda],
  ['Wordmark', Wordmark],
])('%s', (_name, Logo) => {
  it('se anuncia como imagen con el nombre de marca', async () => {
    await render(<Logo width={120} />);
    expect(screen.getByRole('image', { name: APP_NAME })).toBeOnTheScreen();
  });

  it('se oculta a lectores de pantalla cuando es decorativo', async () => {
    await render(<Logo width={120} decorative />);
    expect(screen.queryByRole('image', { name: APP_NAME })).not.toBeOnTheScreen();
  });
});
