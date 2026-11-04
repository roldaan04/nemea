import { render, screen, userEvent } from '@testing-library/react-native';
import { Plus } from 'lucide-react-native';

import { Button } from './Button';

describe('Button', () => {
  it.each(['primary', 'secondary', 'ghost'] as const)(
    'variante %s: se anuncia como botón con su texto',
    async (variant) => {
      await render(<Button label="Comenzar reto" variant={variant} onPress={jest.fn()} />);
      expect(screen.getByRole('button', { name: 'Comenzar reto' })).toBeEnabled();
    },
  );

  it('ejecuta onPress al pulsar', async () => {
    const onPress = jest.fn();
    const user = userEvent.setup();
    await render(<Button label="Ver ranking" icon={Plus} onPress={onPress} />);

    await user.press(screen.getByRole('button', { name: 'Ver ranking' }));

    expect(onPress).toHaveBeenCalledTimes(1);
  });

  it('deshabilitado: lo anuncia y no responde', async () => {
    const onPress = jest.fn();
    const user = userEvent.setup();
    await render(<Button label="Comenzar reto" disabled onPress={onPress} />);

    const button = screen.getByRole('button', { name: 'Comenzar reto' });
    await user.press(button);

    expect(button).toBeDisabled();
    expect(onPress).not.toHaveBeenCalled();
  });

  it('cargando: anuncia ocupado, ignora pulsaciones y mantiene el texto para su ancho', async () => {
    const onPress = jest.fn();
    const user = userEvent.setup();
    await render(<Button label="Guardar" loading onPress={onPress} />);

    const button = screen.getByRole('button', { name: 'Guardar' });
    await user.press(button);

    expect(button).toBeBusy();
    expect(button).toBeDisabled();
    expect(onPress).not.toHaveBeenCalled();
    expect(screen.getByText('Guardar')).toBeOnTheScreen();
  });
});
