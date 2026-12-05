import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, userEvent } from '@testing-library/react-native';

import { useMyParticipations } from '@/features/participations/api';
import {
  participation,
  participationInProgress,
} from '@/features/participations/__fixtures__/participations';
import type { Participation } from '@/features/participations/types';
import { toApiError } from '@/shared/api/errors';

import { juggling, sprint, triples } from '../__fixtures__/challenges';
import { useChallengeCatalog } from '../api';
import { ChallengesScreen } from './ChallengesScreen';

const mockRouter = { push: jest.fn() };
const mockParams: { tab?: string } = {};
jest.mock('expo-router', () => ({
  useRouter: () => mockRouter,
  useLocalSearchParams: () => mockParams,
}));
jest.mock('@/features/participations/api', () => ({ useMyParticipations: jest.fn() }));
jest.mock('../api', () => ({
  ...jest.requireActual('../api'),
  useChallengeCatalog: jest.fn(),
}));

type CatalogResult = ReturnType<typeof useChallengeCatalog>;
const useCatalog = jest.mocked(useChallengeCatalog);
const useMine = jest.mocked(useMyParticipations);
const OTHER_ID = '20000000-0000-4000-8000-000000000002';

function mineResult(items: Participation[]): ReturnType<typeof useMyParticipations> {
  return {
    isPending: false,
    isError: false,
    data: items,
    hasNextPage: false,
    isFetchingNextPage: false,
    fetchNextPage: jest.fn(),
    refetch: jest.fn(),
  } as unknown as ReturnType<typeof useMyParticipations>;
}

function catalogResult(overrides: Partial<CatalogResult> = {}): CatalogResult {
  return {
    isPending: false,
    isError: false,
    isFetchNextPageError: false,
    isRefetchError: false,
    isFetchingNextPage: false,
    isRefetching: false,
    hasNextPage: false,
    data: [triples, juggling, sprint],
    error: null,
    fetchNextPage: jest.fn(async () => undefined),
    refetch: jest.fn(async () => undefined),
    ...overrides,
  } as unknown as CatalogResult;
}

let queryClient: QueryClient;

async function renderCatalog(result: CatalogResult = catalogResult()) {
  useCatalog.mockReturnValue(result);
  await render(
    <QueryClientProvider client={queryClient}>
      <ChallengesScreen />
    </QueryClientProvider>,
  );
  return result;
}

beforeEach(() => {
  jest.clearAllMocks();
  delete mockParams.tab;
  queryClient = new QueryClient();
});

afterEach(() => queryClient.clear());

describe('ChallengesScreen', () => {
  it('carga: esqueleto anunciado como progreso', async () => {
    await renderCatalog(catalogResult({ isPending: true, data: undefined }));

    expect(screen.getByLabelText('Cargando retos')).toBeOnTheScreen();
  });

  it('error: mensaje humano y «Reintentar» vuelve a pedir el catálogo', async () => {
    const user = userEvent.setup();
    const result = await renderCatalog(catalogResult({ isError: true, data: undefined }));

    expect(screen.getByText(/No hemos podido cargar los retos/)).toBeOnTheScreen();
    await user.press(screen.getByRole('button', { name: 'Reintentar' }));

    expect(result.refetch).toHaveBeenCalledTimes(1);
  });

  it('si falla «tira para actualizar», se conserva la lista y se avisa sin taparla', async () => {
    // Regresión (auditoría M5): TanStack marca `isError` en un refresco fallido con datos.
    const result = await renderCatalog(
      catalogResult({
        isError: true,
        isRefetchError: true,
        error: toApiError(0, { code: 'network_error', message: 'x', details: null }),
      }),
    );

    expect(screen.queryByTestId('error-state')).toBeNull();
    expect(screen.getByTestId('catalog-list')).toBeOnTheScreen();
    expect(screen.getByText('No hemos podido actualizar los retos.')).toBeOnTheScreen();
    await userEvent.setup().press(screen.getByRole('button', { name: 'Reintentar' }));
    expect(result.refetch).toHaveBeenCalled();
  });

  it('lista: tarjetas con su modalidad y abrir una lleva al detalle', async () => {
    const user = userEvent.setup();
    await renderCatalog();

    expect(screen.getByRole('header', { name: 'Retos' })).toBeOnTheScreen();
    expect(screen.getByRole('button', { name: /^100 metros\. Reto solo libre/ })).toBeOnTheScreen();
    await user.press(screen.getByRole('button', { name: /^Triples seguidos\. Reto de Liga/ }));

    expect(mockRouter.push).toHaveBeenCalledWith({
      pathname: '/challenges/[id]',
      params: { id: triples.id },
    });
  });

  it.each([
    ['Liga', 'league'],
    ['Libres', 'soloFree'],
  ] as const)('la pestaña «%s» pide el filtro %s', async (label, filter) => {
    const user = userEvent.setup();
    await renderCatalog();

    await user.press(screen.getByRole('tab', { name: label }));

    expect(useCatalog).toHaveBeenLastCalledWith(filter);
    expect(screen.getByRole('tab', { name: label })).toBeSelected();
  });

  it('vacío: mensaje propio de cada pestaña', async () => {
    const user = userEvent.setup();
    await renderCatalog(catalogResult({ data: [] }));

    await user.press(screen.getByRole('tab', { name: 'Liga' }));

    expect(screen.getByRole('header', { name: 'Aún no hay retos de Liga' })).toBeOnTheScreen();
  });

  it('«Mis retos»: sin participaciones, estado vacío y vuelta a «Todos»', async () => {
    const user = userEvent.setup();
    useMine.mockReturnValue(mineResult([]));
    await renderCatalog();

    await user.press(screen.getByRole('tab', { name: 'Mis retos' }));
    expect(screen.getByRole('header', { name: 'Aún no has hecho ningún reto' })).toBeOnTheScreen();
    expect(screen.getByText('Elige uno y empieza a medir.')).toBeOnTheScreen();

    await user.press(screen.getByRole('button', { name: 'Ver todos los retos' }));
    expect(screen.getByRole('tab', { name: 'Todos' })).toBeSelected();
  });

  it('«Ver mis retos» desde Perfil abre directamente «Mis retos» (`?tab=mine`)', async () => {
    mockParams.tab = 'mine';
    useMine.mockReturnValue(mineResult([]));
    await renderCatalog();

    expect(screen.getByRole('tab', { name: 'Mis retos' })).toBeSelected();
  });

  it('«Jugar reto de Liga» desde Ranking abre la pestaña «Liga» (`?tab=league`)', async () => {
    mockParams.tab = 'league';
    await renderCatalog();

    expect(screen.getByRole('tab', { name: 'Liga' })).toBeSelected();
    expect(useCatalog).toHaveBeenLastCalledWith('league');
  });

  it('«Mis retos»: un intento en curso ofrece siempre «Continuar intento»', async () => {
    const user = userEvent.setup();
    const current = participationInProgress();
    useMine.mockReturnValue(mineResult([current, participation({ id: OTHER_ID })]));
    await renderCatalog();

    await user.press(screen.getByRole('tab', { name: 'Mis retos' }));
    const buttons = screen.getAllByRole('button', { name: 'Continuar intento' });
    await user.press(buttons[0]!);

    expect(buttons).toHaveLength(1);
    expect(mockRouter.push).toHaveBeenCalledWith({
      pathname: '/participations/[id]',
      params: { id: current.id },
    });
  });

  describe('paginación', () => {
    it('al llegar al final pide la página siguiente', async () => {
      const result = await renderCatalog(catalogResult({ hasNextPage: true }));

      await fireEvent(screen.getByTestId('catalog-list'), 'endReached');

      expect(result.fetchNextPage).toHaveBeenCalledTimes(1);
    });

    it('no repite la petición mientras ya está cargando más', async () => {
      const result = await renderCatalog(
        catalogResult({ hasNextPage: true, isFetchingNextPage: true }),
      );

      await fireEvent(screen.getByTestId('catalog-list'), 'endReached');

      expect(result.fetchNextPage).not.toHaveBeenCalled();
      expect(screen.getByLabelText('Cargando más retos')).toBeOnTheScreen();
    });

    it('si falla cargar más, «Reintentar» vuelve a pedir esa página', async () => {
      const user = userEvent.setup();
      const result = await renderCatalog(
        catalogResult({
          hasNextPage: true,
          isError: true,
          isFetchNextPageError: true,
          error: toApiError(0, { code: 'network_error', message: 'Sin red', details: null }),
        }),
      );

      expect(screen.getByText('No hemos podido cargar más retos.')).toBeOnTheScreen();
      await user.press(screen.getByRole('button', { name: 'Reintentar' }));

      expect(result.fetchNextPage).toHaveBeenCalledTimes(1);
    });

    it('con un cursor inválido, «Reintentar» reinicia el listado desde el principio', async () => {
      const user = userEvent.setup();
      const reset = jest.spyOn(QueryClient.prototype, 'resetQueries');
      const result = await renderCatalog(
        catalogResult({
          hasNextPage: true,
          isError: true,
          isFetchNextPageError: true,
          error: toApiError(422, { code: 'invalid_cursor', message: 'x', details: null }),
        }),
      );

      await user.press(screen.getByRole('button', { name: 'Reintentar' }));

      expect(reset).toHaveBeenCalledWith({ queryKey: ['challenges', 'catalog', 'all'] });
      expect(result.fetchNextPage).not.toHaveBeenCalled();
      reset.mockRestore();
    });
  });
});
