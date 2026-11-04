import { fireEvent, render, screen, userEvent } from '@testing-library/react-native';

import { NBSP } from '@/shared/util/format';

import { HomeView, type HomeViewProps } from './HomeView';
import { homeMock, homeMockFirstTime } from './mocks';
import type { HomeState } from './types';

function renderHome(state: HomeState, overrides: Partial<HomeViewProps> = {}) {
  const handlers = {
    onRetry: jest.fn(),
    onOpenChallenge: jest.fn(),
    onBrowseChallenges: jest.fn(),
    ...overrides,
  };
  return { handlers, rendered: render(<HomeView state={state} {...handlers} />) };
}

/** El carrusel mide su ancho al maquetarse; en tests hay que simular ese evento. */
async function layoutCarousel() {
  await fireEvent(screen.getByTestId('featured-carousel'), 'layout', {
    nativeEvent: { layout: { width: 343, height: 260, x: 0, y: 0 } },
  });
}

describe('HomeView', () => {
  it('carga: muestra el esqueleto anunciado como progreso', async () => {
    await renderHome({ status: 'loading' }).rendered;

    expect(screen.getByLabelText('Cargando tu inicio')).toBeOnTheScreen();
  });

  it('error: mensaje humano y «Reintentar» llama a onRetry', async () => {
    const user = userEvent.setup();
    const { handlers, rendered } = renderHome({ status: 'error' });
    await rendered;

    expect(screen.getByText(/No hemos podido cargar tu inicio/)).toBeOnTheScreen();
    await user.press(screen.getByRole('button', { name: 'Reintentar' }));

    expect(handlers.onRetry).toHaveBeenCalledTimes(1);
  });

  describe('con datos', () => {
    const state: HomeState = { status: 'success', data: homeMock };

    it('cabecera: saludo, nivel y saldos con lectura completa', async () => {
      await renderHome(state).rendered;

      expect(screen.getByRole('header', { name: '¡Hola, David!' })).toBeOnTheScreen();
      expect(screen.getByText('Nivel 12')).toBeOnTheScreen();
      expect(screen.getByLabelText(`320${NBSP}monedas, 48${NBSP}diamantes`)).toBeOnTheScreen();
    });

    it('Liga: contador x/y a partir de los huecos y cuándo se reinician', async () => {
      await renderHome(state).rendered;

      expect(screen.getByRole('header', { name: 'Tus retos de Liga' })).toBeOnTheScreen();
      expect(screen.getByLabelText('2 de 3 retos de Liga usados esta semana')).toBeOnTheScreen();
      expect(screen.getByLabelText(/Reto de Liga 1: 10 triples seguidos/)).toBeOnTheScreen();
      expect(screen.getByText('Tus huecos de Liga se reinician el lunes.')).toBeOnTheScreen();
    });

    it('hueco libre: invita a elegir el tercer reto y lleva al catálogo', async () => {
      const user = userEvent.setup();
      const { handlers, rendered } = renderHome(state);
      await rendered;

      await user.press(
        screen.getByRole('button', { name: 'Hueco de Liga libre. Elige tu tercer reto' }),
      );

      expect(handlers.onBrowseChallenges).toHaveBeenCalledTimes(1);
    });

    it('destacados: cada hero es un botón que anuncia su posición y abre el reto', async () => {
      const user = userEvent.setup();
      const { handlers, rendered } = renderHome(state);
      await rendered;
      await layoutCarousel();

      const hero = screen.getByRole('button', { name: /^Reto destacado 1 de 3: 10 triples/ });
      await user.press(hero);

      expect(handlers.onOpenChallenge).toHaveBeenCalledWith('triples-seguidos');
    });

    it('recomendados: tarjetas pulsables y «Ver todos» al catálogo', async () => {
      const user = userEvent.setup();
      const { handlers, rendered } = renderHome(state);
      await rendered;

      await user.press(screen.getByRole('button', { name: /^Dominio de balón\. Reto Libre/ }));
      await user.press(screen.getByRole('button', { name: 'Ver todos' }));

      expect(handlers.onOpenChallenge).toHaveBeenCalledWith('dominio-de-balon');
      expect(handlers.onBrowseChallenges).toHaveBeenCalledTimes(1);
    });
  });

  describe('primera vez', () => {
    const state: HomeState = { status: 'success', data: homeMockFirstTime };

    it('sustituye la Liga por la invitación a hacer el primer reto', async () => {
      const user = userEvent.setup();
      const { handlers, rendered } = renderHome(state);
      await rendered;

      expect(
        screen.getByRole('header', { name: 'Aún no has hecho ningún reto' }),
      ).toBeOnTheScreen();
      expect(screen.getByText(/Tienes 3\shuecos de Liga/)).toBeOnTheScreen();
      expect(screen.queryByRole('header', { name: 'Tus retos de Liga' })).not.toBeOnTheScreen();

      await user.press(screen.getByRole('button', { name: 'Haz tu primer reto' }));
      expect(handlers.onBrowseChallenges).toHaveBeenCalledTimes(1);
    });
  });
});
