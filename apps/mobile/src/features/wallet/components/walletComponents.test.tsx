import { render, screen, userEvent } from '@testing-library/react-native';
import * as Haptics from 'expo-haptics';

import { achievement, celebration, record, wallet } from '../__fixtures__/wallet';
import { AchievementsGrid } from './AchievementsGrid';
import { CelebrationModal } from './CelebrationHost';
import { levelFraction, LevelProgress } from './LevelProgress';
import { RecordsList } from './RecordsList';

jest.mock('expo-haptics', () => ({
  notificationAsync: jest.fn(async () => undefined),
  NotificationFeedbackType: { Success: 'success' },
}));

describe('LevelProgress', () => {
  it('fracción del nivel acotada', () => {
    expect(levelFraction({ xp: 200, level_xp: 100, next_level_xp: 300 })).toBe(0.5);
    expect(levelFraction({ xp: 50, level_xp: 100, next_level_xp: 300 })).toBe(0);
    expect(levelFraction({ xp: 900, level_xp: 100, next_level_xp: 300 })).toBe(1);
    expect(levelFraction({ xp: 0, level_xp: 0, next_level_xp: 0 })).toBe(1);
  });

  it('anuncia nivel y lo que falta', async () => {
    await render(<LevelProgress wallet={wallet()} />);
    expect(
      screen.getByLabelText('Nivel 2. 250 de experiencia; te faltan 50 para el nivel 3'),
    ).toBeOnTheScreen();
  });
});

describe('AchievementsGrid', () => {
  it('distingue bloqueados y desbloqueados con texto, no solo color', async () => {
    await render(
      <AchievementsGrid
        achievements={[
          achievement({ unlocked_at: '2026-12-02T11:00:00Z' }),
          achievement({ key: 'first_podium', title: 'Primer podio', description: 'Podio.' }),
        ]}
      />,
    );
    expect(screen.getByText('1 de 2 desbloqueados')).toBeOnTheScreen();
    expect(screen.getByLabelText(/Primer reto, desbloqueado/)).toBeOnTheScreen();
    expect(screen.getByLabelText(/Primer podio, bloqueado/)).toBeOnTheScreen();
  });
});

describe('RecordsList', () => {
  it('vacío: explica cómo conseguir récords', async () => {
    await render(<RecordsList records={[]} />);
    expect(screen.getByText(/Aún no tienes récords/)).toBeOnTheScreen();
  });

  it('muestra el mejor resultado con su unidad', async () => {
    await render(<RecordsList records={[record()]} />);
    expect(screen.getByLabelText(/Triples seguidos: 12.triples/)).toBeOnTheScreen();
  });
});

describe('CelebrationModal', () => {
  it('celebra con háptica y se cierra con el botón', async () => {
    const user = userEvent.setup();
    const onClose = jest.fn();
    await render(<CelebrationModal celebration={celebration()} onClose={onClose} />);

    expect(
      screen.getByLabelText('Nivel 3. Sigue sumando XP con cada reto validado.'),
    ).toBeOnTheScreen();
    expect(Haptics.notificationAsync).toHaveBeenCalledWith('success');
    await user.press(screen.getByRole('button', { name: '¡Vamos!' }));
    expect(onClose).toHaveBeenCalledTimes(1);
  });
});
