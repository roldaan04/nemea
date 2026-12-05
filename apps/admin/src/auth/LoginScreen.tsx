import { useState, type FormEvent } from 'react';

import { AuthError } from './gateway';
import { useAuth, type SignOutReason } from './AuthProvider';

const SIGN_OUT_NOTICE: Record<SignOutReason, string | null> = {
  user: null,
  idle: 'Hemos cerrado tu sesión tras un rato sin actividad.',
  expired: 'Tu sesión ha caducado. Vuelve a entrar.',
  no_access: 'Esta cuenta no tiene permiso de revisión.',
};

export function LoginScreen() {
  const { gateway, refresh, lastSignOut } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const notice = lastSignOut ? SIGN_OUT_NOTICE[lastSignOut] : null;

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await gateway.signIn(email.trim(), password);
      setPassword('');
      await refresh();
    } catch (caught) {
      setError(caught instanceof AuthError ? caught.message : 'No hemos podido iniciar sesión.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth">
      <form className="card auth-card" onSubmit={(event) => void submit(event)} noValidate>
        <h1 className="h2">Panel de revisión</h1>
        <p className="muted">Acceso solo para el equipo de validación.</p>
        {notice ? (
          <p className="notice" role="status">
            {notice}
          </p>
        ) : null}
        <label className="field">
          <span className="label">Email</span>
          <input
            type="email"
            autoComplete="username"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        </label>
        <label className="field">
          <span className="label">Contraseña</span>
          <input
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
        </label>
        {error ? (
          <p className="error" role="alert">
            {error}
          </p>
        ) : null}
        <button className="btn primary" type="submit" disabled={busy || !email || !password}>
          {busy ? 'Entrando…' : 'Entrar'}
        </button>
      </form>
    </main>
  );
}
