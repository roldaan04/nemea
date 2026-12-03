import { render, screen, userEvent } from '@testing-library/react-native';

import type { ActivityItem } from '../types';
import { ActivityRow } from './ActivityRow';

const NOW = new Date('2026-12-20T12:00:00Z');

function item(overrides: Partial<ActivityItem> = {}): ActivityItem {
  return {
    id: 'a1',
    kind: 'overtaken',
    title: 'Te han superado',
    body: 'Ana te ha adelantado en el ranking de amigos.',
    link: '/ranking?tab=friends',
    payload: {},
    actor: null,
    read: false,
    created_at: '2026-12-20T11:55:00Z',
    ...overrides,
  };
}

describe('ActivityRow', () => {
  it('un aviso nuevo se anuncia como tal, con cuándo pasó', async () => {
    await render(<ActivityRow item={item()} now={NOW} onPress={jest.fn()} />);

    expect(
      screen.getByRole('button', {
        name: 'Nuevo. Te han superado. Ana te ha adelantado en el ranking de amigos. hace 5 min',
      }),
    ).toBeOnTheScreen();
  });

  it('leído: sin «Nuevo»', async () => {
    await render(<ActivityRow item={item({ read: true })} now={NOW} onPress={jest.fn()} />);

    expect(screen.getByRole('button', { name: /^Te han superado\./ })).toBeOnTheScreen();
  });

  it('un tipo desconocido se muestra igual (la API puede crecer)', async () => {
    const user = userEvent.setup();
    const onPress = jest.fn();
    await render(
      <ActivityRow
        item={item({ kind: 'algo_nuevo', title: 'Novedad', body: 'Texto' })}
        now={NOW}
        onPress={onPress}
      />,
    );

    await user.press(screen.getByText('Novedad'));
    expect(onPress).toHaveBeenCalledTimes(1);
  });
});
