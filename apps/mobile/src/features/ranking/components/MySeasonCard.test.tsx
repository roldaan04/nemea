import { render, screen, userEvent } from '@testing-library/react-native';

import { NBSP } from '@/shared/util/format';

import { entry } from '../__fixtures__/rankings';
import { MySeasonCard, type MySeasonCardProps } from './MySeasonCard';

const ME = entry({ rank: 2, username: 'yo', display_name: 'Javi', points: 240, is_me: true });
const LEADER = entry({ rank: 1, username: 'roldan04', display_name: 'Roldan04', points: 340 });

async function renderCard(overrides: Partial<MySeasonCardProps> = {}) {
  const props: MySeasonCardProps = {
    me: ME,
    ahead: LEADER,
    totalPlayers: 2,
    slots: { used: 1, total: 3 },
    onPlayLeague: jest.fn(),
    onOpenPlayer: jest.fn(),
    ...overrides,
  };
  await render(<MySeasonCard {...props} />);
  return props;
}

describe('MySeasonCard', () => {
  it('tu puesto, tus puntos y cuánto te falta para el de delante (abre su perfil)', async () => {
    const user = userEvent.setup();
    const props = await renderCard();

    expect(
      screen.getByLabelText(`Vas 2.º de 2${NBSP}jugadores, con 240${NBSP}puntos`),
    ).toBeOnTheScreen();
    const gap = screen.getByRole('button', {
      name: `Te faltan 100${NBSP}puntos para alcanzar a Roldan04, 1.º`,
    });
    await user.press(gap);
    expect(props.onOpenPlayer).toHaveBeenCalledWith('roldan04');
  });

  it('primero: lo celebra en vez de dar distancia', async () => {
    await renderCard({ me: { ...ME, rank: 1 }, ahead: null });

    expect(screen.getByText('Vas primero. Que no te alcancen.')).toBeOnTheScreen();
    expect(screen.queryByTestId('gap-to-ahead')).toBeNull();
  });

  it('sin puntos: explica cómo entrar en la tabla', async () => {
    await renderCard({ me: null, ahead: null });

    expect(screen.getByText(/Aún no puntúas este mes/)).toBeOnTheScreen();
  });

  it('huecos de Liga: usados de los de la API y acceso a jugar si queda alguno', async () => {
    const user = userEvent.setup();
    const props = await renderCard();

    expect(screen.getByLabelText('Retos de Liga esta semana: 1 de 3 usados')).toBeOnTheScreen();
    await user.press(screen.getByRole('button', { name: 'Jugar reto de Liga' }));
    expect(props.onPlayLeague).toHaveBeenCalled();
  });

  it('sin huecos: no ofrece jugar y avisa de cuándo vuelven', async () => {
    await renderCard({ slots: { used: 3, total: 3 } });

    expect(screen.queryByRole('button', { name: 'Jugar reto de Liga' })).toBeNull();
    expect(screen.getByText(/El lunes tienes más/)).toBeOnTheScreen();
  });

  it('mientras cargan los huecos, no se muestra esa parte', async () => {
    await renderCard({ slots: null });

    expect(screen.queryByText('Retos de Liga esta semana')).toBeNull();
  });
});
