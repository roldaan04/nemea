import { render, screen, userEvent } from '@testing-library/react-native';

import { NBSP } from '@/shared/util/format';

import { attempt, participation } from '../__fixtures__/participations';
import { ParticipationCard, participationProgressLabel } from './ParticipationCard';

describe('participationProgressLabel', () => {
  it('en marcha: intentos que quedan y validaciones pendientes', () => {
    const p = participation({
      attempts_used: 1,
      attempts: [attempt({ validation_status: 'pending' })],
    });
    expect(participationProgressLabel(p)).toBe(
      `En marcha · te quedan 1${NBSP}intento · 1 por validar`,
    );
  });

  it('en marcha sin intentos: lo dice claro', () => {
    expect(participationProgressLabel(participation({ attempts_used: 2 }))).toBe(
      'En marcha · sin intentos',
    );
  });

  it('terminada: solo el estado', () => {
    expect(
      participationProgressLabel(participation({ state: 'completed', attempts_used: 2 })),
    ).toBe('Terminado');
  });
});

describe('ParticipationCard', () => {
  it('Liga con marca validada: marca, puesto en el reto y puntos de la semana', async () => {
    await render(
      <ParticipationCard
        participation={participation({
          best_result: 12,
          league_rank: 2,
          league_field_size: 5,
          league_points: 110,
        })}
        onOpen={jest.fn()}
      />,
    );

    expect(screen.getByText(`12${NBSP}triples`)).toBeOnTheScreen();
    expect(screen.getByTestId('participation-standing')).toHaveTextContent(
      `2.º de 5 · +110${NBSP}pts`,
    );
    expect(screen.getByRole('button', { name: /Vas 2\.º de 5/ })).toBeOnTheScreen();
  });

  it('sin marca validada: lo indica y no muestra puesto', async () => {
    await render(<ParticipationCard participation={participation()} onOpen={jest.fn()} />);

    expect(screen.getByText('Sin marca validada')).toBeOnTheScreen();
    expect(screen.queryByTestId('participation-standing')).toBeNull();
  });

  it('tocar la tarjeta abre la participación', async () => {
    const user = userEvent.setup();
    const onOpen = jest.fn();
    const p = participation();
    await render(<ParticipationCard participation={p} onOpen={onOpen} />);

    await user.press(screen.getByRole('button', { name: /^Triples seguidos\. Reto de Liga/ }));
    expect(onOpen).toHaveBeenCalledWith(p);
  });
});
