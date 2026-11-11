import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import { AppShell, ProtectedRoute } from './components/layout';
import {
  LandingPage,
  LoginPage,
  RegisterPage,
  SetupPage,
  OverviewPage,
  RolloutsPage,
  RolloutDetailPage,
  GatePage,
  GuardPage,
  ChroniclePage,
  SettingsPage,
} from './pages';

export const App: React.FC = () => {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            {/* Public Landing Experience */}
            <Route path="/" element={<LandingPage />} />

            {/* Authentication & Setup */}
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/signup" element={<Navigate to="/register" replace />} />
            <Route path="/setup" element={<SetupPage />} />

            {/* Authenticated Operator Shell */}
            <Route path="/app" element={<ProtectedRoute />}>
              <Route element={<AppShell />}>
                <Route index element={<OverviewPage />} />
                <Route path="rollouts" element={<RolloutsPage />} />
                <Route path="rollouts/:rolloutId" element={<RolloutDetailPage />} />
                <Route path="gate" element={<GatePage />} />
                <Route path="guard" element={<GuardPage />} />
                <Route path="chronicle" element={<ChroniclePage />} />
                <Route path="settings" element={<SettingsPage />} />
              </Route>
            </Route>

            {/* Fallback */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
};

export default App;
