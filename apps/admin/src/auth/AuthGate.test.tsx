import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

import { fakeGateway, renderWithProviders } from '@/test/fakes';

import { AuthGate } from './AuthGate';

const Panel = () => <p>Contenido protegido</p>;

describe('AuthGate', () => {
  it('pide contraseña y después el segundo factor antes de mostrar el panel', async () => {
    const user = userEvent.setup();
    renderWithProviders(
      <AuthGate>
        <Panel />
      </AuthGate>,
      { gateway: fakeGateway('none') },
    );

    await user.type(await screen.findByLabelText('Email'), 'rita@example.com');
    await user.type(screen.getByLabelText('Contraseña'), 'secreta');
    await user.click(screen.getByRole('button', { name: 'Entrar' }));

    expect(await screen.findByText('Verificación en dos pasos')).toBeInTheDocument();
    expect(screen.queryByText('Contenido protegido')).not.toBeInTheDocument();

    await user.type(screen.getByLabelText('Código'), '123456');
    await user.click(screen.getByRole('button', { name: 'Verificar' }));
    expect(await screen.findByText('Contenido protegido')).toBeInTheDocument();
  });

  it('un error de login es genérico y no deja pasar', async () => {
    const user = userEvent.setup();
    renderWithProviders(
      <AuthGate>
        <Panel />
      </AuthGate>,
      { gateway: fakeGateway('none') },
    );
    await user.type(await screen.findByLabelText('Email'), 'rita@example.com');
    await user.type(screen.getByLabelText('Contraseña'), 'mala');
    await user.click(screen.getByRole('button', { name: 'Entrar' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Email o contraseña incorrectos.');
  });

  it('el alta del 2FA muestra el QR y la clave', async () => {
    renderWithProviders(
      <AuthGate>
        <Panel />
      </AuthGate>,
      { gateway: fakeGateway('aal1-enroll') },
    );
    expect(await screen.findByAltText(/Código QR/)).toBeInTheDocument();
    expect(screen.getByText('ABC123')).toBeInTheDocument();
  });

  it('un código incorrecto no da acceso', async () => {
    const user = userEvent.setup();
    renderWithProviders(
      <AuthGate>
        <Panel />
      </AuthGate>,
      { gateway: fakeGateway('aal1-verify') },
    );
    await user.type(await screen.findByLabelText('Código'), '000000');
    await user.click(screen.getByRole('button', { name: 'Verificar' }));
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Código incorrecto'));
    expect(screen.queryByText('Contenido protegido')).not.toBeInTheDocument();
  });
});
