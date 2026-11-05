import { render, screen, userEvent } from '@testing-library/react-native';

import { triples } from '@/features/challenges/__fixtures__/challenges';

import type { LeagueWeek } from '../types';
import { LeagueSection } from './LeagueSection';

// Se conserva para la Fase 3 (Inicio la oculta hasta que la API tenga huecos de Liga).
const week: LeagueWeek = {
  slots: [{ kind: 'used', challenge: triples }, { kind: 'free' }, { kind: 'free' }],
  resetsAt: '2026-11-09T00:00:00+01:00',
};

describe('LeagueSection', () => {
  it('contador x/y a partir de los huecos y cuándo se reinician', async () => {
    await render(<LeagueSection league={week} onChooseChallenge={jest.fn()} />);

    expect(screen.getByRole('header', { name: 'Tus retos de Liga' })).toBeOnTheScreen();
    expect(screen.getByLabelText('1 de 3 retos de Liga usados esta semana')).toBeOnTheScreen();
    expect(screen.getByLabelText(/Reto de Liga 1: Triples seguidos/)).toBeOnTheScreen();
    expect(screen.getByText('Tus huecos de Liga se reinician el lunes.')).toBeOnTheScreen();
  });

  it('un hueco libre invita a elegir reto', async () => {
    const user = userEvent.setup();
    const onChooseChallenge = jest.fn();
    await render(<LeagueSection league={week} onChooseChallenge={onChooseChallenge} />);

    await user.press(
      screen.getByRole('button', { name: 'Hueco de Liga libre. Elige tu segundo reto' }),
    );

    expect(onChooseChallenge).toHaveBeenCalledTimes(1);
  });
});
