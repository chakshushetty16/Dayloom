import { useEffect } from 'react';
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { AuthProvider } from './auth/AuthContext';
import {
  GuestOnlyMiddleware,
  LandingAuthMiddleware,
  RequireAuthMiddleware,
} from './middleware/AuthMiddleware';
import { LoginPage } from './pages/LoginPage';
import { HomePage } from './pages/HomePage';
import { CreatePage } from './pages/CreatePage';
import { GeneratingPage } from './pages/GeneratingPage';
import { EditorPage } from './pages/EditorPage';
import { VaultPage } from './pages/VaultPage';
import { TemplatesPage } from './pages/TemplatesPage';
import { CustomizePage } from './pages/CustomizePage';
import { ExportPage } from './pages/ExportPage';
import { PlansPage } from './pages/PlansPage';
import { AllPages } from './pages/AllPages';

const TITLES = {
  '/': 'Dayloom — Login',
  '/index.html': 'Dayloom — Login',
  '/login': 'Dayloom — Login',
  '/login.html': 'Dayloom — Login',
  '/home': 'Dayloom — Home',
  '/home.html': 'Dayloom — Home',
  '/create': 'Dayloom — Journal · Add photos',
  '/create.html': 'Dayloom — Journal · Add photos',
  '/generating': 'Dayloom — Journal · Generating',
  '/generating.html': 'Dayloom — Journal · Generating',
  '/editor': 'Dayloom — Journal · Story editor',
  '/editor.html': 'Dayloom — Journal · Story editor',
  '/vault': 'Dayloom — Vault',
  '/vault.html': 'Dayloom — Vault',
  '/templates': 'Dayloom — Studio · Pick a design',
  '/templates.html': 'Dayloom — Studio · Pick a design',
  '/customize': 'Dayloom — Studio · Customise',
  '/customize.html': 'Dayloom — Studio · Customise',
  '/export': 'Dayloom — Studio · Export',
  '/export.html': 'Dayloom — Studio · Export',
  '/plans': 'Dayloom — Plan & account',
  '/plans.html': 'Dayloom — Plan & account',
  '/all-pages': 'Dayloom — All pages',
  '/all-pages.html': 'Dayloom — All pages',
};

function TitleAndScrollSync() {
  const { pathname } = useLocation();

  useEffect(() => {
    document.title = TITLES[pathname] || 'Dayloom — Login';
    window.scrollTo(0, 0);
  }, [pathname]);

  return null;
}

export function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <TitleAndScrollSync />
        <Routes>
          <Route element={<LandingAuthMiddleware />}>
            <Route path="/" element={<LoginPage />} />
            <Route path="/index.html" element={<LoginPage />} />
          </Route>
          <Route element={<GuestOnlyMiddleware />}>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/login.html" element={<LoginPage />} />
          </Route>
          <Route element={<RequireAuthMiddleware />}>
            <Route path="/home" element={<HomePage />} />
            <Route path="/home.html" element={<HomePage />} />
            <Route path="/create" element={<CreatePage />} />
            <Route path="/create.html" element={<CreatePage />} />
            <Route path="/generating" element={<GeneratingPage />} />
            <Route path="/generating.html" element={<GeneratingPage />} />
            <Route path="/editor" element={<EditorPage />} />
            <Route path="/editor.html" element={<EditorPage />} />
            <Route path="/vault" element={<VaultPage />} />
            <Route path="/vault.html" element={<VaultPage />} />
            <Route path="/templates" element={<TemplatesPage />} />
            <Route path="/templates.html" element={<TemplatesPage />} />
            <Route path="/customize" element={<CustomizePage />} />
            <Route path="/customize.html" element={<CustomizePage />} />
            <Route path="/export" element={<ExportPage />} />
            <Route path="/export.html" element={<ExportPage />} />
            <Route path="/plans" element={<PlansPage />} />
            <Route path="/plans.html" element={<PlansPage />} />
          </Route>
          <Route path="/all-pages" element={<AllPages />} />
          <Route path="/all-pages.html" element={<AllPages />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
