import { render, screen } from '@testing-library/react-native';
import { Coins, Gem } from 'lucide-react-native';

import { StatTile } from './StatTile';

describe('StatTile', () => {
  it('muestra cifra y etiqueta y se lee como una sola frase', async () => {
    await render(<StatTile icon={Coins} iconColor="coins" value="150" label="Monedas" />);

    expect(screen.getByText('150')).toBeOnTheScreen();
    expect(screen.getByText('Monedas')).toBeOnTheScreen();
    expect(screen.getByLabelText('150 Monedas')).toBeOnTheScreen();
  });

  it('admite una lectura explícita cuando la cifra sola no se entiende', async () => {
    await render(
      <StatTile
        icon={Gem}
        iconColor="diamonds"
        value="50–200"
        label="Diamantes"
        accessibilityLabel="Recompensa: de 50 a 200 diamantes"
      />,
    );

    expect(screen.getByLabelText('Recompensa: de 50 a 200 diamantes')).toBeOnTheScreen();
  });
});
