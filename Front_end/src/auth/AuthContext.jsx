import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { checkAuthentication, logoutSession } from '../lib/authApi';

const FALLBACK_AUTH = {
  status: 'unauthenticated',
  user: null,
  error: null,
  refreshAuth: async () => false,
  signOut: async () => {},
};

const AuthContext = createContext(FALLBACK_AUTH);

export function AuthProvider({ children }) {
  const [state, setState] = useState({
    status: 'checking',
    user: null,
    error: null,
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
    let cancelled = false;

    checkAuthentication().then((result) => {
      if (!cancelled) {
        applyCheckResult(result);
      }
    });

    return () => {
      cancelled = true;
    };
  }, [applyCheckResult]);

  const refreshAuth = useCallback(async () => {
    setState((prev) => ({ ...prev, status: 'checking', error: null }));
    const result = await checkAuthentication();
    return applyCheckResult(result);
  }, [applyCheckResult]);

  const signOut = useCallback(async () => {
    await logoutSession();
    setState({
      status: 'unauthenticated',
      user: null,
      error: null,
    });
  }, []);

  const value = useMemo(
    () => ({
      ...state,
      refreshAuth,
      signOut,
    }),
    [state, refreshAuth, signOut]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
