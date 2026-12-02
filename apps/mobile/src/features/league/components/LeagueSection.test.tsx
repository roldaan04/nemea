import { render, screen, userEvent } from '@testing-library/react-native';

import { leagueWeek, participation } from '@/features/participations/__fixtures__/participations';

import { toLeagueWeek } from '../types';
import { LeagueSection } from './LeagueSection';

// Semana de la API (lunes 7 a las 00:00 en Madrid = domingo 23:00 UTC).
const week = toLeagueWeek(leagueWeek({ resets_at: '2026-12-06T23:00:00Z' }));

describe('LeagueSection', () => {
  it('contador x/y a partir de los huecos y cuándo se reinician', async () => {
    await render(
      <LeagueSection league={week} onChooseChallenge={jest.fn()} onOpenParticipation={jest.fn()} />,
    );

    expect(screen.getByRole('header', { name: 'Tus retos de Liga' })).toBeOnTheScreen();
    expect(screen.getByLabelText('1 de 3 retos de Liga usados esta semana')).toBeOnTheScreen();
    expect(screen.getByLabelText(/Reto de Liga 1: Triples seguidos/)).toBeOnTheScreen();
    expect(screen.getByText('Tus huecos de Liga se reinician el lunes.')).toBeOnTheScreen();
  });

  it('un hueco libre invita a elegir reto', async () => {
    const user = userEvent.setup();
    const onChooseChallenge = jest.fn();
    await render(
      <LeagueSection
        league={week}
        onChooseChallenge={onChooseChallenge}
        onOpenParticipation={jest.fn()}
      />,
    );

    await user.press(
      screen.getByRole('button', { name: 'Hueco de Liga libre. Elige tu segundo reto' }),
    );

    expect(onChooseChallenge).toHaveBeenCalledTimes(1);
  });

  it('un hueco usado abre su participación', async () => {
    const user = userEvent.setup();
    const onOpenParticipation = jest.fn();
    await render(
      <LeagueSection
        league={week}
        onChooseChallenge={jest.fn()}
        onOpenParticipation={onOpenParticipation}
      />,
    );

    await user.press(screen.getByRole('button', { name: /^Reto de Liga 1: Triples seguidos/ }));

    expect(onOpenParticipation).toHaveBeenCalledWith(participation().id);
  });
});
