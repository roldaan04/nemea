import { useEffect, useState, type FormEvent } from 'react';

import { AuthError, type TotpEnrollment } from './gateway';
import { useAuth } from './AuthProvider';

/**
 * Segundo factor (TOTP). La API rechaza cualquier petición de revisión sin `aal2`; aquí se da de
 * alta el factor la primera vez (`enroll`) o se verifica en cada inicio de sesión (`verify`).
 */
export function MfaScreen({ mode }: { mode: 'enroll' | 'verify' }) {
  const { gateway, refresh, signOut } = useAuth();
  const [enrollment, setEnrollment] = useState<TotpEnrollment | null>(null);
  const [code, setCode] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (mode !== 'enroll') return;
    let cancelled = false;
    gateway
      .enrollTotp()
      .then((result) => {
        if (!cancelled) setEnrollment(result);
      })
      .catch(() => {
        if (!cancelled) setError('No hemos podido preparar el segundo factor. Recarga la página.');
      });
    return () => {
      cancelled = true;
    };
  }, [gateway, mode]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await gateway.verifyTotp(code, enrollment?.factorId);
      await refresh();
    } catch (caught) {
      setCode('');
      setError(
        caught instanceof AuthError ? caught.message : 'Código incorrecto. Prueba otra vez.',
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth">
      <form className="card auth-card" onSubmit={(event) => void submit(event)} noValidate>
        <h1 className="h2">Verificación en dos pasos</h1>
        {mode === 'enroll' ? (
          <>
            <p className="muted">
              Escanea el código con tu app de autenticación (Google Authenticator, 1Password,
              Authy…) y escribe el código de 6 dígitos.
            </p>
            {enrollment ? (
              <div className="qr">
                <img src={enrollment.qrCode} alt="Código QR para la app de autenticación" />
                <p className="caption">
                  ¿No puedes escanearlo? Clave: <code>{enrollment.secret}</code>
                </p>
              </div>
            ) : (
              <p className="muted" role="status">
                Preparando…
              </p>
            )}
          </>
        ) : (
          <p className="muted">Escribe el código de 6 dígitos de tu app de autenticación.</p>
        )}
        <label className="field">
          <span className="label">Código</span>
          <input
            inputMode="numeric"
            autoComplete="one-time-code"
            pattern="\d{6}"
            maxLength={6}
            value={code}
            onChange={(event) => setCode(event.target.value.replace(/\D/g, ''))}
          />
        </label>
        {error ? (
          <p className="error" role="alert">
            {error}
          </p>
        ) : null}
        <button
          className="btn primary"
          type="submit"
          disabled={busy || code.length !== 6 || (mode === 'enroll' && !enrollment)}
        >
          {busy ? 'Verificando…' : 'Verificar'}
        </button>
        <button className="btn ghost" type="button" onClick={() => void signOut('user')}>
          Salir
        </button>
      </form>
    </main>
  );
}
