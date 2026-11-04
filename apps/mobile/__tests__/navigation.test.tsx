import { renderRouter, screen } from 'expo-router/testing-library';

import RootLayout from '../app/_layout';
import TabsLayout from '../app/(tabs)/_layout';
import ChallengesScreen from '../app/(tabs)/challenges';
import FriendsScreen from '../app/(tabs)/friends';
import HomeScreen from '../app/(tabs)/index';
import ProfileScreen from '../app/(tabs)/profile';
import RankingScreen from '../app/(tabs)/ranking';

const routes = {
  _layout: RootLayout,
  '(tabs)/_layout': TabsLayout,
  '(tabs)/index': HomeScreen,
  '(tabs)/challenges': ChallengesScreen,
  '(tabs)/ranking': RankingScreen,
  '(tabs)/friends': FriendsScreen,
  '(tabs)/profile': ProfileScreen,
};

describe('Navegación por tabs', () => {
  it('abre Inicio por defecto y expone las 5 tabs', async () => {
    const router = await renderRouter(routes, { initialUrl: '/' });

    expect(router.getPathname()).toBe('/');
    expect(screen.getByRole('header', { name: 'Inicio' })).toBeOnTheScreen();
    // La tab bar por defecto expone role="button"; el bloque 3 la sustituye por TabBar propia
    // con role="tab" y este test pasará a comprobar el rol.
    for (const label of ['Inicio', 'Retos', 'Ranking', 'Amigos', 'Perfil']) {
      expect(screen.getByLabelText(new RegExp(`^${label}`))).toBeOnTheScreen();
    }
  });

  it.each([
    ['/challenges', 'Retos'],
    ['/ranking', 'Ranking'],
    ['/friends', 'Amigos'],
    ['/profile', 'Perfil'],
  ])('resuelve %s', async (url, title) => {
    const router = await renderRouter(routes, { initialUrl: url });

    expect(router.getPathname()).toBe(url);
    expect(screen.getByRole('header', { name: title })).toBeOnTheScreen();
  });
});
