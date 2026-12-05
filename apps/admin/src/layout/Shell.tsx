import type { ReactNode } from 'react';
import { NavLink } from 'react-router';

import { useAuth } from '@/auth/AuthProvider';
import { isApiError } from '@/api/client';
import { useStaffMe } from '@/review/api';

const ROLE_LABEL = { validator: 'Revisor', admin: 'Administración' } as const;

/**
 * Marco del panel. Antes de mostrar nada confirma con la API (`GET /admin/me`) que la cuenta es
 * del equipo y que la sesión tiene segundo factor; el `ApiProvider` cierra la sesión si no.
 */
export function Shell({ children }: { children: ReactNode }) {
  const { signOut } = useAuth();
  const me = useStaffMe(true);

  if (me.isPending) {
    return (
      <main className="auth" aria-busy="true">
        <p className="muted">Comprobando permisos…</p>
      </main>
    );
  }
  if (me.isError) {
    const forbidden = isApiError(me.error) && me.error.status === 403;
    return (
      <main className="auth">
        <div className="card auth-card">
          <p className="error" role="alert">
            {forbidden ? 'Esta cuenta no tiene permiso de revisión.' : me.error.message}
          </p>
          <button className="btn ghost" type="button" onClick={() => void me.refetch()}>
            Reintentar
          </button>
          <button className="btn ghost" type="button" onClick={() => void signOut('user')}>
            Salir
          </button>
        </div>
      </main>
    );
  }

  return (
    <div className="shell">
      <header className="topbar">
        <strong className="h3">Panel de revisión</strong>
        <nav aria-label="Secciones">
          <NavLink to="/" end className="nav-link">
            Cola
          </NavLink>
          <NavLink to="/history" className="nav-link">
            Historial
          </NavLink>
        </nav>
        <span className="spacer" />
        <span className="label muted">
          {me.data.display_name} · @{me.data.username} · {ROLE_LABEL[me.data.role]}
        </span>
        <button className="btn ghost small" type="button" onClick={() => void signOut('user')}>
          Salir
        </button>
      </header>
      <main className="content">{children}</main>
    </div>
  );
}
