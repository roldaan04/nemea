import { fireEvent, render, screen, userEvent } from '@testing-library/react-native';

import { juggling, sprint, triples } from '@/features/challenges/__fixtures__/challenges';

import { HomeView, type HomeViewProps } from './HomeView';
import type { HomeData, HomeState } from './types';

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

const data: HomeData = {
  displayName: 'David',
  featured: [triples, sprint],
  recommended: [juggling],
};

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
    const state: HomeState = { status: 'success', data };

    it('cabecera: saludo con el nombre visible, sin nivel ni saldos inventados', async () => {
      await renderHome(state).rendered;

      expect(screen.getByRole('header', { name: '¡Hola, David!' })).toBeOnTheScreen();
      expect(screen.queryByText(/Nivel/)).not.toBeOnTheScreen();
      expect(screen.queryByLabelText(/monedas,.*diamantes/)).not.toBeOnTheScreen();
    });

    it('no muestra la Liga hasta que la API tenga huecos (Fase 3)', async () => {
      await renderHome(state).rendered;

      expect(screen.queryByRole('header', { name: 'Tus retos de Liga' })).not.toBeOnTheScreen();
    });

    it('destacados: cada hero anuncia su posición y su modalidad, y abre el reto', async () => {
      const user = userEvent.setup();
      const { handlers, rendered } = renderHome(state);
      await rendered;
      await layoutCarousel();

      await user.press(
        screen.getByRole('button', {
          name: /^Reto destacado 1 de 2: Triples seguidos\. Reto de Liga/,
        }),
      );
      expect(handlers.onOpenChallenge).toHaveBeenCalledWith(triples.id);

      expect(
        screen.getByRole('button', {
          name: /^Reto destacado 2 de 2: 100 metros\. Reto solo libre/,
        }),
      ).toBeOnTheScreen();
      expect(screen.getByText('Solo libre')).toBeOnTheScreen();
    });

    it('recomendados: tarjetas pulsables y «Ver todos» al catálogo', async () => {
      const user = userEvent.setup();
      const { handlers, rendered } = renderHome(state);
      await rendered;

      await user.press(screen.getByRole('button', { name: /^Dominio de balón\. Reto de Liga/ }));
      await user.press(screen.getByRole('button', { name: 'Ver todos' }));

      expect(handlers.onOpenChallenge).toHaveBeenCalledWith(juggling.id);
      expect(handlers.onBrowseChallenges).toHaveBeenCalledTimes(1);
    });
  });

  it('catálogo vacío: mensaje en lugar de secciones vacías', async () => {
    await renderHome({
      status: 'success',
      data: { displayName: 'David', featured: [], recommended: [] },
    }).rendered;

    expect(screen.getByRole('header', { name: 'Los retos están en camino' })).toBeOnTheScreen();
    expect(screen.queryByTestId('featured-carousel')).not.toBeOnTheScreen();
    expect(screen.queryByRole('header', { name: 'Retos recomendados' })).not.toBeOnTheScreen();
  });
});
