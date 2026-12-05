import '@fontsource/inter/400.css';
import '@fontsource/inter/500.css';
import '@fontsource/inter/600.css';
import '@fontsource/sora/600.css';
import '@fontsource/sora/700.css';
import './styles.css';

import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';

import { ApiProvider } from '@/api/ApiProvider';
import { isApiError } from '@/api/client';
import { AuthProvider } from '@/auth/AuthProvider';
import { supabaseGateway } from '@/auth/gateway';
import { config, ConfigError } from '@/config/env';
import { applyTheme } from '@/theme/theme';

import { App } from './App';

applyTheme();
const root = createRoot(document.getElementById('root') as HTMLElement);

try {
  const { apiUrl, idleTimeoutMs } = config();
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        // Un 4xx no mejora reintentando (y un 401/403 ya lo gestiona ApiProvider).
        retry: (failures, error) => !(isApiError(error) && error.status < 500) && failures < 2,
        refetchOnWindowFocus: true,
      },
    },
  });
  root.render(
    <StrictMode>
      <QueryClientProvider client={queryClient}>
        <AuthProvider
          gateway={supabaseGateway()}
          idleTimeoutMs={idleTimeoutMs}
          onSignedOut={() => queryClient.clear()}
        >
          <ApiProvider baseUrl={apiUrl}>
            <App />
          </ApiProvider>
        </AuthProvider>
      </QueryClientProvider>
    </StrictMode>,
  );
} catch (error) {
  if (!(error instanceof ConfigError)) throw error;
  root.render(
    <main className="auth">
      <p className="error" role="alert">
        Configuración incorrecta: {error.message}. Revisa el .env del panel.
      </p>
    </main>,
  );
}
