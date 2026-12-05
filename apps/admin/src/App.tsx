import { BrowserRouter, Navigate, Route, Routes } from 'react-router';

import { AuthGate } from '@/auth/AuthGate';
import { Shell } from '@/layout/Shell';
import { HistoryScreen } from '@/review/HistoryScreen';
import { QueueScreen } from '@/review/QueueScreen';

export function App() {
  return (
    <AuthGate>
      <BrowserRouter>
        <Shell>
          <Routes>
            <Route path="/" element={<QueueScreen />} />
            <Route path="/history" element={<HistoryScreen />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Shell>
      </BrowserRouter>
    </AuthGate>
  );
}
