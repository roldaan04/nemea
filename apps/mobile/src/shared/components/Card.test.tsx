import { render, screen, userEvent } from '@testing-library/react-native';

import { AppText } from './AppText';
import { Card } from './Card';

describe('Card', () => {
  it('estática: renderiza su contenido sin rol de botón', async () => {
    await render(
      <Card>
        <AppText>Contenido</AppText>
      </Card>,
    );

    expect(screen.getByText('Contenido')).toBeOnTheScreen();
    expect(screen.queryByRole('button')).not.toBeOnTheScreen();
  });

  it('pulsable: es un botón con etiqueta accesible y ejecuta onPress', async () => {
    const onPress = jest.fn();
    const user = userEvent.setup();
    await render(
      <Card onPress={onPress} accessibilityLabel="Dominio de balón, reto Libre">
        <AppText>Dominio de balón</AppText>
      </Card>,
    );

    await user.press(screen.getByRole('button', { name: 'Dominio de balón, reto Libre' }));

    expect(onPress).toHaveBeenCalledTimes(1);
  });
});
