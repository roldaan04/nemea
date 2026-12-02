import { renderRouter, screen } from 'expo-router/testing-library';

import type { AppGate } from '@/navigation/appGate';

import RootLayout from '../app/_layout';
import AuthLayout from '../app/(auth)/_layout';
import ForgotPasswordScreen from '../app/(auth)/forgot-password';
import ResetPasswordScreen from '../app/(auth)/reset-password';
import SignInScreen from '../app/(auth)/sign-in';
import SignUpScreen from '../app/(auth)/sign-up';
import VerifyEmailScreen from '../app/(auth)/verify-email';
import WelcomeScreen from '../app/(auth)/welcome';
import SetupLayout from '../app/(setup)/_layout';
import CreateProfileScreen from '../app/(setup)/create-profile';
import TabsLayout from '../app/(tabs)/_layout';
import ChallengesScreen from '../app/(tabs)/challenges';
import FriendsScreen from '../app/(tabs)/friends';
import HomeScreen from '../app/(tabs)/index';
import ProfileLayout from '../app/(tabs)/profile/_layout';
import EditProfileScreen from '../app/(tabs)/profile/edit';
import ProfileScreen from '../app/(tabs)/profile/index';
import RankingScreen from '../app/(tabs)/ranking';
import ChallengeDetailScreen from '../app/challenges/[id]';
import ParticipationScreen from '../app/participations/[id]/index';
import AuthCallbackScreen from '../app/auth/callback';
import PrivacyScreen from '../app/legal/privacy';
import TermsScreen from '../app/legal/terms';

const mockGate: { current: AppGate } = { current: 'ready' };

jest.mock('@/navigation/appGate', () => ({
  useAppGate: () => ({ gate: mockGate.current, retry: jest.fn() }),
}));
jest.mock('@/features/auth/authSync', () => ({ startAuthSync: () => () => undefined }));
// El splash animado tiene su propio test: aquí termina al instante.
jest.mock('@/navigation/LoadingSplash', () => {
  const { useEffect } = jest.requireActual('react');
  const { Text } = jest.requireActual('react-native');
  return {
    LoadingSplash: ({ onIntroFinished }: { onIntroFinished?: () => void }) => {
      useEffect(() => onIntroFinished?.(), [onIntroFinished]);
      return <Text accessibilityLabel="Cargando">…</Text>;
    },
  };
});
// Sin red en los tests: /me devuelve un perfil fijo.
jest.mock('@/features/profile/api', () => ({
  ...jest.requireActual('@/features/profile/api'),
  fetchMe: jest.fn(async () => ({ display_name: 'Ana', username: 'ana' })),
}));
jest.mock('@/shared/config/env', () => ({
  envResult: {
    ok: true,
    env: {
      apiUrl: 'http://api.test',
      supabaseUrl: 'https://x.supabase.co',
      supabasePublishableKey: 'sb_publishable_x',
    },
  },
  requireEnv: () => ({ apiUrl: 'http://api.test' }),
}));
// Catálogo sin red: el cliente HTTP responde con un reto fijo.
jest.mock('@/shared/api/client', () => {
  const { challengeDetail } = jest.requireActual('@/features/challenges/__fixtures__/challenges');
  const detail = challengeDetail();
  const fixtures = jest.requireActual('@/features/participations/__fixtures__/participations');
  const bodies: Record<string, unknown> = {
    '/league/week': fixtures.leagueWeek(),
    '/participations': { items: [fixtures.participation()], next_cursor: null },
    '/participations/{participation_id}': fixtures.participation(),
    '/challenges/{challenge_id}/availability': fixtures.availability(),
    '/challenges': { items: [detail], next_cursor: null },
    '/challenges/highlights': { featured: [detail], recommended: [] },
    '/challenges/{challenge_id}': detail,
  };
  return {
    ...jest.requireActual('@/shared/api/client'),
    api: () => ({
      GET: async (path: string) => ({
        data: bodies[path],
        response: new Response(null, { status: bodies[path] ? 200 : 404 }),
      }),
    }),
  };
});

const routes = {
  _layout: RootLayout,
  '(auth)/_layout': AuthLayout,
  '(auth)/welcome': WelcomeScreen,
  '(auth)/sign-in': SignInScreen,
  '(auth)/sign-up': SignUpScreen,
  '(auth)/verify-email': VerifyEmailScreen,
  '(auth)/forgot-password': ForgotPasswordScreen,
  '(auth)/reset-password': ResetPasswordScreen,
  '(setup)/_layout': SetupLayout,
  '(setup)/create-profile': CreateProfileScreen,
  '(tabs)/_layout': TabsLayout,
  '(tabs)/index': HomeScreen,
  '(tabs)/challenges': ChallengesScreen,
  '(tabs)/ranking': RankingScreen,
  '(tabs)/friends': FriendsScreen,
  '(tabs)/profile/_layout': ProfileLayout,
  '(tabs)/profile/index': ProfileScreen,
  '(tabs)/profile/edit': EditProfileScreen,
  'challenges/[id]': ChallengeDetailScreen,
  'participations/[id]/index': ParticipationScreen,
  'legal/terms': TermsScreen,
  'legal/privacy': PrivacyScreen,
  'auth/callback': AuthCallbackScreen,
};

describe('Navegación protegida por sesión', () => {
  it('con perfil: abre Inicio y expone las 5 tabs', async () => {
    mockGate.current = 'ready';
    const router = await renderRouter(routes, { initialUrl: '/' });

    expect(router.getPathname()).toBe('/');
    for (const label of ['Inicio', 'Retos', 'Ranking', 'Amigos', 'Perfil']) {
      expect(screen.getByRole('tab', { name: label })).toBeOnTheScreen();
    }
    expect(screen.getByRole('tab', { name: 'Inicio' })).toBeSelected();
  });

  it.each([
    ['/challenges', 'Retos'],
    ['/ranking', 'Ranking'],
    ['/friends', 'Amigos'],
  ])('con perfil: resuelve %s', async (url, title) => {
    mockGate.current = 'ready';
    const router = await renderRouter(routes, { initialUrl: url });

    expect(router.getPathname()).toBe(url);
    expect(screen.getByRole('header', { name: title })).toBeOnTheScreen();
  });

  it('sin sesión: muestra la bienvenida', async () => {
    mockGate.current = 'signedOut';
    await renderRouter(routes, { initialUrl: '/' });

    expect(
      screen.getByRole('header', { name: 'Retos reales. Resultados medibles.' }),
    ).toBeOnTheScreen();
    expect(screen.queryByRole('tab', { name: 'Inicio' })).not.toBeOnTheScreen();
  });

  it('sin sesión: una ruta de la app redirige fuera de la zona protegida', async () => {
    mockGate.current = 'signedOut';
    await renderRouter(routes, { initialUrl: '/ranking' });

    expect(screen.queryByRole('header', { name: 'Ranking' })).not.toBeOnTheScreen();
    expect(
      screen.getByRole('header', { name: 'Retos reales. Resultados medibles.' }),
    ).toBeOnTheScreen();
  });

  it('sin perfil: lleva a «Crea tu perfil»', async () => {
    mockGate.current = 'needsProfile';
    await renderRouter(routes, { initialUrl: '/' });

    expect(screen.getByRole('header', { name: 'Crea tu perfil' })).toBeOnTheScreen();
  });

  it('cargando: muestra el splash', async () => {
    mockGate.current = 'loading';
    await renderRouter(routes, { initialUrl: '/' });

    expect(screen.getByLabelText('Cargando')).toBeOnTheScreen();
  });

  it('error al cargar el perfil: permite reintentar', async () => {
    mockGate.current = 'error';
    await renderRouter(routes, { initialUrl: '/' });

    expect(screen.getByRole('button', { name: 'Reintentar' })).toBeOnTheScreen();
  });

  it('con perfil: el detalle de un reto se abre sobre las tabs', async () => {
    mockGate.current = 'ready';
    const router = await renderRouter(routes, {
      initialUrl: '/challenges/00000000-0000-4000-8000-000000000001',
    });

    expect(router.getPathname()).toBe('/challenges/00000000-0000-4000-8000-000000000001');
    expect(await screen.findByRole('header', { name: 'Triples seguidos' })).toBeOnTheScreen();
    expect(screen.queryByRole('tab', { name: 'Inicio' })).not.toBeOnTheScreen();
  });

  it('sin sesión: el detalle de un reto redirige fuera de la zona protegida', async () => {
    mockGate.current = 'signedOut';
    await renderRouter(routes, { initialUrl: '/challenges/00000000-0000-4000-8000-000000000001' });

    expect(screen.queryByRole('header', { name: 'Triples seguidos' })).not.toBeOnTheScreen();
    expect(
      screen.getByRole('header', { name: 'Retos reales. Resultados medibles.' }),
    ).toBeOnTheScreen();
  });

  it('con perfil: una participación se abre sobre las tabs', async () => {
    mockGate.current = 'ready';
    const router = await renderRouter(routes, {
      initialUrl: '/participations/20000000-0000-4000-8000-000000000001',
    });

    expect(router.getPathname()).toBe('/participations/20000000-0000-4000-8000-000000000001');
    expect(await screen.findByRole('header', { name: 'Triples seguidos' })).toBeOnTheScreen();
    expect(screen.queryByRole('tab', { name: 'Inicio' })).not.toBeOnTheScreen();
  });

  it('sin sesión: una participación redirige fuera de la zona protegida', async () => {
    mockGate.current = 'signedOut';
    await renderRouter(routes, {
      initialUrl: '/participations/20000000-0000-4000-8000-000000000001',
    });

    expect(screen.queryByRole('header', { name: 'Triples seguidos' })).not.toBeOnTheScreen();
    expect(
      screen.getByRole('header', { name: 'Retos reales. Resultados medibles.' }),
    ).toBeOnTheScreen();
  });

  it('las pantallas legales son accesibles sin sesión', async () => {
    mockGate.current = 'signedOut';
    const router = await renderRouter(routes, { initialUrl: '/legal/terms' });

    expect(router.getPathname()).toBe('/legal/terms');
    expect(screen.getByRole('header', { name: 'Términos de uso' })).toBeOnTheScreen();
  });
});
