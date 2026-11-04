import { render, screen, userEvent } from '@testing-library/react-native';

import { SegmentedTabs } from './SegmentedTabs';

const OPTIONS = [
  { key: 'all', label: 'Todos' },
  { key: 'league', label: 'Liga' },
  { key: 'free', label: 'Libres' },
] as const;

type Key = (typeof OPTIONS)[number]['key'];

describe('SegmentedTabs', () => {
  it('expone un tablist con cada opción como tab y marca la seleccionada', async () => {
    await render(
      <SegmentedTabs<Key>
        options={OPTIONS}
        selectedKey="league"
        onChange={jest.fn()}
        accessibilityLabel="Filtro de retos"
      />,
    );

    // Un tablist agrupa (no es enfocable), así que se localiza por su etiqueta.
    expect(screen.getByLabelText('Filtro de retos')).toHaveProp('accessibilityRole', 'tablist');
    expect(screen.getByRole('tab', { name: 'Liga' })).toBeSelected();
    expect(screen.getByRole('tab', { name: 'Todos' })).not.toBeSelected();
  });

  it('notifica el cambio solo al pulsar una opción distinta', async () => {
    const onChange = jest.fn();
    const user = userEvent.setup();
    await render(
      <SegmentedTabs<Key>
        options={OPTIONS}
        selectedKey="all"
        onChange={onChange}
        accessibilityLabel="Filtro de retos"
      />,
    );

    await user.press(screen.getByRole('tab', { name: 'Todos' }));
    await user.press(screen.getByRole('tab', { name: 'Libres' }));

    expect(onChange).toHaveBeenCalledTimes(1);
    expect(onChange).toHaveBeenCalledWith('free');
  });
});
