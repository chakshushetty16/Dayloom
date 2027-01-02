import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';

const PUBLIC_AUTH_PATHS = new Set([
  '/',
  '/index.html',
  '/login',
  '/login.html',
]);

function resolveReturnPath(location) {
  const from = location.state?.from;
  if (!from || typeof from.pathname !== 'string') {
    return '/home';
  }
  const pathname = from.pathname;
  if (!pathname.startsWith('/') || pathname.startsWith('//') || PUBLIC_AUTH_PATHS.has(pathname)) {
    return '/home';
  }
  return `${pathname}${from.search || ''}${from.hash || ''}`;
}

export function AuthCheckingScreen() {
  return (
    <section className="page app-page" id="auth-checking" aria-busy="true" aria-live="polite">
      <main
        className="wrap"
        style={{
          minHeight: '100vh',
          display: 'grid',
          placeItems: 'center',
        }}
      >
        <div className="card" style={{ maxWidth: 420, width: '100%', textAlign: 'center', padding: 36 }}>
          <div className="logo" style={{ justifyContent: 'center', marginBottom: 18 }}>
            <span className="brand-sun" aria-hidden="true"><i /><i /><i /></span>
            <span>dayloom</span>
          </div>
          <h1 style={{ fontSize: 30, marginBottom: 8 }}>Checking your session</h1>
          <p className="mut">Verifying authentication before opening your space…</p>
        </div>
      </main>
    </section>
  );
}

/**
 * Middleware for the initial landing routes (`/` and `/index.html`).
 * Checks authentication first: sends authenticated users to `/home`,
 * and renders the login landing page for unauthenticated visitors.
 */
export function LandingAuthMiddleware() {
  const { status, demoMode } = useAuth();
  const location = useLocation();

  if (demoMode) {
    return <Outlet />;
  }

  if (status === 'checking') {
    return <AuthCheckingScreen />;
  }

  if (status === 'authenticated') {
    return <Navigate to={`/home${location.search}`} replace />;
  }

  return <Outlet />;
}

/**
 * Middleware for explicit guest-only routes (`/login`, `/login.html`).
 * Redirects already-authenticated users to their requested destination or `/home`.
 */
export function GuestOnlyMiddleware() {
  const { status, demoMode } = useAuth();
  const location = useLocation();

  if (demoMode) {
    return <Outlet />;
  }

  if (status === 'checking') {
    return <AuthCheckingScreen />;
  }

  if (status === 'authenticated') {
    return <Navigate to={resolveReturnPath(location)} replace />;
  }

  return <Outlet />;
}

/**
 * Middleware for protected application routes.
 * Redirects unauthenticated users to `/login` while preserving their target path.
 */
export function RequireAuthMiddleware() {
  const { status } = useAuth();
  const location = useLocation();

  if (status === 'checking') {
    return <AuthCheckingScreen />;
  }

  if (status === 'unauthenticated') {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  return <Outlet />;
}
