import { render, screen, userEvent } from '@testing-library/react-native';
import { Target } from 'lucide-react-native';

import { EmptyState } from './EmptyState';
import { ErrorState } from './ErrorState';

describe('EmptyState', () => {
  it('muestra título como encabezado y mensaje, sin CTA si no se pide', async () => {
    await render(
      <EmptyState icon={Target} title="Aún no hay retos" message="Elige uno y empieza a medir." />,
    );

    expect(screen.getByRole('header', { name: 'Aún no hay retos' })).toBeOnTheScreen();
    expect(screen.getByText('Elige uno y empieza a medir.')).toBeOnTheScreen();
    expect(screen.queryByRole('button')).not.toBeOnTheScreen();
  });

  it('con acción: muestra el CTA y lo ejecuta', async () => {
    const onPress = jest.fn();
    const user = userEvent.setup();
    await render(
      <EmptyState
        icon={Target}
        title="Aún no has hecho ningún reto"
        message="Elige uno y empieza a medir."
        action={{ label: 'Haz tu primer reto', onPress }}
      />,
    );

    await user.press(screen.getByRole('button', { name: 'Haz tu primer reto' }));

    expect(onPress).toHaveBeenCalledTimes(1);
  });
});

describe('ErrorState', () => {
  it('se anuncia como alerta con mensaje humano y permite reintentar', async () => {
    const onRetry = jest.fn();
    const user = userEvent.setup();
    await render(<ErrorState onRetry={onRetry} />);

    // El contenedor agrupa (no es enfocable): se verifica que es una región en vivo de alerta.
    const container = screen.getByTestId('error-state');
    expect(container).toHaveProp('accessibilityRole', 'alert');
    expect(container).toHaveProp('accessibilityLiveRegion', 'polite');
    expect(screen.getByRole('header', { name: 'Algo ha fallado' })).toBeOnTheScreen();

    await user.press(screen.getByRole('button', { name: 'Reintentar' }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});
