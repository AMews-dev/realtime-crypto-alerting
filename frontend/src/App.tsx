
import { useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';

import { useAuthStore } from './features/auth/authStore';
import { MainLayout } from './components/layout/MainLayout';
import { AuthPage } from './features/auth/pages/AuthPage';
import { AlertsPage } from './features/alerts/AlertsPage';
import { DashboardPage } from './features/coins/pages/DashboardPage';

import './App.css';
import { ProtectedRoute } from './components/layout/ProtectedRoute';

function App() {
  const checkAuth = useAuthStore((state) => state.checkAuth);
  const isLoading = useAuthStore((state) => state.isLoading);

  useEffect(() => {
    checkAuth();
  }, [checkAuth]);

  if (isLoading) {
    return <div>Authentifizierung wird geprüft...</div>;
  }

  return (
    <BrowserRouter>
      <Routes>
        {/* Öffentliche Routen */}
        <Route path="/login" element={<AuthPage />} />
        <Route path="/register" element={<AuthPage />} />

        {/* Geschützte Routen */}
        <Route element={<ProtectedRoute />}>
          <Route element={<MainLayout />}>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/alerts" element={<AlertsPage />} />
          </Route>
        </Route>

        {/* Fallback */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
