import { render, screen, userEvent } from '@testing-library/react-native';

import { challengeDetail } from '@/features/challenges/__fixtures__/challenges';
import { toApiError } from '@/shared/api/errors';

import { availability, participation } from '../__fixtures__/participations';
import { useCreateParticipation } from '../api';
import {
  ConfirmParticipationSheet,
  type ConfirmParticipationSheetProps,
} from './ConfirmParticipationSheet';

jest.mock('../api', () => ({ useCreateParticipation: jest.fn() }));

const mockMutate = jest.fn();

function givenMutation(overrides: Record<string, unknown> = {}) {
  jest.mocked(useCreateParticipation).mockReturnValue({
    mutate: mockMutate,
    isPending: false,
    isError: false,
    error: null,
    ...overrides,
  } as never);
}

function props(overrides: Partial<ConfirmParticipationSheetProps> = {}) {
  return {
    visible: true,
    challenge: challengeDetail({ warm_up: ['Movilidad de hombros.'], safety: ['Pista seca.'] }),
    availability: availability(),
    onClose: jest.fn(),
    onCreated: jest.fn(),
    ...overrides,
  };
}

beforeEach(() => {
  jest.clearAllMocks();
  givenMutation();
});

describe('ConfirmParticipationSheet', () => {
  it('muestra calentamiento y seguridad del reto (datos del catálogo)', async () => {
    await render(<ConfirmParticipationSheet {...props()} />);

    expect(screen.getByRole('header', { name: 'Calentamiento' })).toBeOnTheScreen();
    expect(screen.getByText('•  Movilidad de hombros.')).toBeOnTheScreen();
    expect(screen.getByRole('header', { name: 'Seguridad' })).toBeOnTheScreen();
    expect(screen.getByText('•  Pista seca.')).toBeOnTheScreen();
  });

  it('explica que la Liga gasta un hueco y no se puede deshacer', async () => {
    await render(<ConfirmParticipationSheet {...props()} />);

    expect(screen.getByRole('radio', { name: 'Reto de Liga' })).toBeChecked();
    expect(
      screen.getByText(
        /Consume 1 de tus 3 huecos semanales y no se puede deshacer\. Te quedan 2\./,
      ),
    ).toBeOnTheScreen();
  });

  it('Liga y Libre se pagan de tus monedas', async () => {
    await render(<ConfirmParticipationSheet {...props()} />);

    expect(screen.getAllByText(/Entrada: 100.monedas \(tienes 500\)\./)).toHaveLength(2);
  });

  it('sin monedas suficientes la Liga se desactiva y recuerda las monedas del lunes', async () => {
    await render(
      <ConfirmParticipationSheet
        {...props({
          availability: availability({
            entry_cost_coins: 150,
            coins: 40,
            league: { available: false, reason: 'insufficient_coins' },
            free: { available: false, reason: 'insufficient_coins' },
          }),
        })}
      />,
    );

    expect(screen.getByRole('radio', { name: 'Reto de Liga' })).toBeDisabled();
    expect(screen.getByText(/Cada lunes recibes monedas nuevas\./)).toBeOnTheScreen();
  });

  it('sin monedas suficientes el Libre se desactiva y explica cuánto falta', async () => {
    await render(
      <ConfirmParticipationSheet
        {...props({
          availability: availability({
            entry_cost_coins: 150,
            coins: 40,
            free: { available: false, reason: 'insufficient_coins' },
          }),
        })}
      />,
    );

    const free = screen.getByRole('radio', { name: 'Libre' });
    expect(free).toBeDisabled();
    expect(screen.getByText(/Necesitas 150.monedas y tienes 40\./)).toBeOnTheScreen();
  });

  it('la misma intención reutiliza su clave en reintentos y dobles toques', async () => {
    const user = userEvent.setup();
    await render(<ConfirmParticipationSheet {...props()} />);
    const confirm = screen.getByRole('button', { name: 'Usar como reto de Liga' });

    await user.press(confirm);
    await user.press(confirm);

    const keys = mockMutate.mock.calls.map(([input]) => input.idempotencyKey);
    expect(keys).toHaveLength(2);
    expect(keys[0]).toMatch(/^[A-Za-z0-9_-]{8,100}$/);
    expect(keys[1]).toBe(keys[0]);
  });

  it('abrir la confirmación otra vez es una intención nueva con otra clave', async () => {
    const user = userEvent.setup();
    const sheet = await render(<ConfirmParticipationSheet {...props()} />);
    await user.press(screen.getByRole('button', { name: 'Usar como reto de Liga' }));

    await sheet.rerender(<ConfirmParticipationSheet {...props({ visible: false })} />);
    await sheet.rerender(<ConfirmParticipationSheet {...props()} />);
    await user.press(screen.getByRole('button', { name: 'Usar como reto de Liga' }));

    const [first, second] = mockMutate.mock.calls.map(([input]) => input.idempotencyKey);
    expect(second).not.toBe(first);
  });

  it('elegir Libre envía el modo Libre', async () => {
    const user = userEvent.setup();
    await render(<ConfirmParticipationSheet {...props()} />);

    await user.press(screen.getByRole('radio', { name: 'Libre' }));
    await user.press(screen.getByRole('button', { name: 'Empezar en Libre' }));

    expect(mockMutate.mock.calls[0][0]).toMatchObject({ mode: 'free' });
  });

  it('una modalidad no disponible se desactiva con su motivo y se preselecciona la otra', async () => {
    await render(
      <ConfirmParticipationSheet
        {...props({
          availability: availability({
            league: { available: false, reason: 'already_used_this_week' },
          }),
        })}
      />,
    );

    expect(screen.getByRole('radio', { name: 'Reto de Liga' })).toBeDisabled();
    expect(screen.getByText('Ya has usado este reto como Liga esta semana.')).toBeOnTheScreen();
    expect(screen.getByRole('radio', { name: 'Libre' })).toBeChecked();
  });

  it('muestra el mensaje de la API si no se puede empezar', async () => {
    givenMutation({
      isError: true,
      error: toApiError(409, {
        code: 'league_slots_exhausted',
        message: 'Ya has usado tus 3 retos de Liga de esta semana.',
        details: null,
      }),
    });

    await render(<ConfirmParticipationSheet {...props()} />);

    expect(screen.getByText('Ya has usado tus 3 retos de Liga de esta semana.')).toBeOnTheScreen();
  });

  it('al crearla avisa con la participación de la API', async () => {
    const user = userEvent.setup();
    const onCreated = jest.fn();
    const created = participation();
    mockMutate.mockImplementation((_input, options) => options.onSuccess(created));
    await render(<ConfirmParticipationSheet {...props({ onCreated })} />);

    await user.press(screen.getByRole('button', { name: 'Usar como reto de Liga' }));

    expect(onCreated).toHaveBeenCalledWith(created);
  });
});
