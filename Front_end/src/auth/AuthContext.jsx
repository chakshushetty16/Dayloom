import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { checkAuthentication, logoutSession } from '../lib/authApi';
import {
  DEMO_USER,
  isDemoMode,
  isDemoSignedOut,
  setDemoSignedIn,
  setDemoSignedOut,
} from '../lib/demoMode';

const FALLBACK_AUTH = {
  status: 'unauthenticated',
  user: null,
  error: null,
  demoMode: false,
  refreshAuth: async () => false,
  signInDemo: () => {},
  signOut: async () => {},
};

const AuthContext = createContext(FALLBACK_AUTH);

export function AuthProvider({ children }) {
  const demoMode = isDemoMode();
  const [state, setState] = useState(() => {
    if (demoMode) {
      return isDemoSignedOut()
        ? { status: 'unauthenticated', user: null, error: null }
        : { status: 'authenticated', user: DEMO_USER, error: null };
    }
    return {
      status: 'checking',
      user: null,
      error: null,
    };
  });

  const applyCheckResult = useCallback((result) => {
    setState({
      status: result.authenticated ? 'authenticated' : 'unauthenticated',
      user: result.user,
      error: result.error,
    });
    return result.authenticated;
  }, []);

  useEffect(() => {
    if (demoMode) return undefined;
    let cancelled = false;

    checkAuthentication().then((result) => {
      if (!cancelled) {
        applyCheckResult(result);
      }
    });

    return () => {
      cancelled = true;
    };
  }, [applyCheckResult, demoMode]);

  const refreshAuth = useCallback(async () => {
    if (demoMode) {
      setDemoSignedIn();
      setState({ status: 'authenticated', user: DEMO_USER, error: null });
      return true;
    }
    setState((prev) => ({ ...prev, status: 'checking', error: null }));
    const result = await checkAuthentication();
    return applyCheckResult(result);
  }, [applyCheckResult, demoMode]);

  const signInDemo = useCallback((email) => {
    if (!demoMode) return;
    setDemoSignedIn();
    const trimmed = typeof email === 'string' ? email.trim() : '';
    const nextUser = trimmed
      ? {
          ...DEMO_USER,
          email: trimmed,
          full_name: trimmed.split('@')[0].replace(/[._-]+/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()) || DEMO_USER.full_name,
        }
      : DEMO_USER;
    setState({ status: 'authenticated', user: nextUser, error: null });
  }, [demoMode]);

  const signOut = useCallback(async () => {
    if (demoMode) {
      setDemoSignedOut();
      setState({
        status: 'unauthenticated',
        user: null,
        error: null,
      });
      return;
    }
    await logoutSession();
    setState({
      status: 'unauthenticated',
      user: null,
      error: null,
    });
  }, [demoMode]);

  const value = useMemo(
    () => ({
      ...state,
      demoMode,
      refreshAuth,
      signInDemo,
      signOut,
    }),
    [state, demoMode, refreshAuth, signInDemo, signOut]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
