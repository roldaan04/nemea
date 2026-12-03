import { render, screen, userEvent } from '@testing-library/react-native';
import type { BottomTabBarProps } from 'expo-router/js-tabs';

import { TabBar } from './TabBar';

const TABS = ['Inicio', 'Retos', 'Ranking', 'Amigos', 'Perfil'];

function buildProps(selectedIndex = 0, defaultPrevented = false) {
  const routes = TABS.map((title, i) => ({ key: `route-${i}`, name: title.toLowerCase() }));
  const descriptors = Object.fromEntries(
    routes.map((route, i) => [
      route.key,
      { options: { title: TABS[i], tabBarIcon: jest.fn(() => null) } },
    ]),
  );
  const emit = jest.fn(() => ({ defaultPrevented }));
  const navigateToTab = jest.fn();
  const props = {
    state: { index: selectedIndex, routes },
    descriptors,
    emitter: { emit },
    navigateToTab,
    insets: { top: 0, right: 0, bottom: 20, left: 0 },
  } as unknown as BottomTabBarProps;
  return { props, emit, navigateToTab, descriptors };
}

describe('TabBar', () => {
  it('muestra las 5 tabs con rol tab, etiqueta visible y la activa seleccionada', async () => {
    const { props } = buildProps(2);
    await render(<TabBar {...props} />);

    expect(screen.getByLabelText('Navegación principal')).toHaveProp(
      'accessibilityRole',
      'tablist',
    );
    for (const title of TABS) {
      expect(screen.getByRole('tab', { name: title })).toBeOnTheScreen();
      expect(screen.getByText(title)).toBeOnTheScreen();
    }
    expect(screen.getByRole('tab', { name: 'Ranking' })).toBeSelected();
    expect(screen.getByRole('tab', { name: 'Inicio' })).not.toBeSelected();
  });

  it('pinta el icono de cada tab indicando si está activa', async () => {
    const { props, descriptors } = buildProps(0);
    await render(<TabBar {...props} />);

    const homeIcon = descriptors['route-0']?.options.tabBarIcon;
    expect(homeIcon).toHaveBeenCalledWith(expect.objectContaining({ focused: true }));
  });

  it('navega al pulsar una tab no activa', async () => {
    const { props, emit, navigateToTab } = buildProps(0);
    const user = userEvent.setup();
    await render(<TabBar {...props} />);

    await user.press(screen.getByRole('tab', { name: 'Retos' }));

    expect(emit).toHaveBeenCalledWith(
      expect.objectContaining({ type: 'tabPress', target: 'route-1' }),
    );
    expect(navigateToTab).toHaveBeenCalledWith('route-1');
  });

  it('no navega si la tab ya está activa o si el evento se cancela', async () => {
    const user = userEvent.setup();
    const active = buildProps(0);
    await render(<TabBar {...active.props} />);
    await user.press(screen.getByRole('tab', { name: 'Inicio' }));
    expect(active.navigateToTab).not.toHaveBeenCalled();

    const prevented = buildProps(0, true);
    await render(<TabBar {...prevented.props} />);
    await user.press(screen.getByRole('tab', { name: 'Perfil' }));
    expect(prevented.navigateToTab).not.toHaveBeenCalled();
  });

  it.each([
    [3, '3'],
    [12, '9+'],
  ])(
    'distintivo de avisos sin leer (%i → «%s»), también en la etiqueta accesible',
    async (count, text) => {
      const { props, descriptors } = buildProps(0);
      const friends = descriptors['route-3'] as { options: Record<string, unknown> };
      friends.options.tabBarBadge = count;
      await render(<TabBar {...props} />);

      expect(screen.getByText(text)).toBeOnTheScreen();
      expect(screen.getByRole('tab', { name: `Amigos, ${text} sin leer` })).toBeOnTheScreen();
    },
  );

  it('sin avisos no hay distintivo', async () => {
    const { props, descriptors } = buildProps(0);
    const friends = descriptors['route-3'] as { options: Record<string, unknown> };
    friends.options.tabBarBadge = 0;
    await render(<TabBar {...props} />);

    expect(screen.getByRole('tab', { name: 'Amigos' })).toBeOnTheScreen();
  });
});
