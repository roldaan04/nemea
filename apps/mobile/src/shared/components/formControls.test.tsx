import { render, screen, userEvent } from '@testing-library/react-native';
import { useState } from 'react';

import { AppText } from './AppText';
import { Button } from './Button';
import { Checkbox } from './Checkbox';
import { CodeField } from './CodeField';
import { TextField } from './TextField';

describe('TextField', () => {
  it('expone la etiqueta y anuncia el error con icono y texto', async () => {
    await render(
      <TextField
        label="Email"
        value=""
        onChangeText={jest.fn()}
        error="Ese email no parece válido."
      />,
    );

    expect(screen.getByLabelText('Email')).toBeOnTheScreen();
    expect(screen.getByText('Ese email no parece válido.')).toBeOnTheScreen();
  });

  it('en contraseñas permite mostrar y ocultar el texto', async () => {
    const user = userEvent.setup();
    await render(
      <TextField label="Contraseña" value="secreta123" onChangeText={jest.fn()} password />,
    );

    const input = screen.getByLabelText('Contraseña');
    expect(input).toHaveProp('secureTextEntry', true);

    await user.press(screen.getByRole('button', { name: 'Mostrar contraseña' }));

    expect(screen.getByLabelText('Contraseña')).toHaveProp('secureTextEntry', false);
    expect(screen.getByRole('button', { name: 'Ocultar contraseña' })).toBeOnTheScreen();
  });
});

describe('Checkbox', () => {
  it('es una casilla accesible, desmarcada por defecto, que alterna al pulsar', async () => {
    const onChange = jest.fn();
    const user = userEvent.setup();
    await render(
      <Checkbox checked={false} onChange={onChange} accessibilityLabel="Acepto los términos">
        <AppText>Acepto los términos</AppText>
      </Checkbox>,
    );

    const checkbox = screen.getByRole('checkbox', { name: 'Acepto los términos' });
    expect(checkbox).not.toBeChecked();

    await user.press(checkbox);
    expect(onChange).toHaveBeenCalledWith(true);
  });

  it('muestra el error si es obligatoria y no está marcada', async () => {
    await render(
      <Checkbox
        checked={false}
        onChange={jest.fn()}
        accessibilityLabel="Términos"
        error="Tienes que aceptarlos."
      >
        <AppText>Términos</AppText>
      </Checkbox>,
    );

    expect(screen.getByText('Tienes que aceptarlos.')).toBeOnTheScreen();
  });
});

function ControlledCode({ onComplete }: { onComplete: (code: string) => void }) {
  const [code, setCode] = useState('');
  return <CodeField value={code} onChange={setCode} length={6} onComplete={onComplete} />;
}

describe('CodeField', () => {
  it('solo admite dígitos y avisa al completar el código', async () => {
    const onComplete = jest.fn();
    const user = userEvent.setup();
    await render(<ControlledCode onComplete={onComplete} />);

    await user.type(screen.getByLabelText('Código de 6 dígitos'), '12a3456');

    expect(screen.getByLabelText('Código de 6 dígitos')).toHaveDisplayValue('123456');
    expect(onComplete).toHaveBeenCalledWith('123456');
  });
});

describe('Button destructive', () => {
  it('se anuncia como botón y ejecuta la acción', async () => {
    const onPress = jest.fn();
    const user = userEvent.setup();
    await render(<Button label="Eliminar cuenta" variant="destructive" onPress={onPress} />);

    await user.press(screen.getByRole('button', { name: 'Eliminar cuenta' }));

    expect(onPress).toHaveBeenCalledTimes(1);
  });
});
